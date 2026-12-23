"""Reports and the maintainer review queue.

    POST /api/components/{slug}/reports        report a component (signed in, not your own)
    GET  /api/moderation/queue                 maintainers: reported components and Official candidates
    POST /api/moderation/reports/{id}/resolve  maintainers: resolve or dismiss a report

Open reports from `AUTO_FLAG_REPORTS` different people hide a component from
listings (status "flagged") until a maintainer decides. Portfolios that use it
keep building, because releases pin versions; nothing is deleted.
"""
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import selectinload

from ..config import get_settings
from ..deps import DB, CurrentUser
from ..models import Component, ComponentReport, ComponentUse, ComponentVersion, User
from ..ratelimit import RateLimiter
from ..schemas import ModerationQueue, ReportIn, ReportOut, ResolveIn
from ..services import catalog

router = APIRouter(tags=["moderation"])
report_limiter = RateLimiter(limit=10, window_seconds=60)


def require_maintainer(user: CurrentUser) -> User:
    if user.role != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only maintainers can do this")
    return user


@router.post("/api/components/{slug}/reports", response_model=ReportOut, status_code=201,
             dependencies=[Depends(report_limiter)])
def report(slug: str, data: ReportIn, user: CurrentUser, db: DB):
    comp = catalog.get_component(db, slug, user)
    if comp.author_id == user.id:
        raise HTTPException(422, "You can't report your own component; publish a new version or make it private instead")
    # One report per person per component: reporting again updates it and reopens it.
    stmt = (
        insert(ComponentReport)
        .values(id=uuid.uuid4(), component_id=comp.id, reporter_id=user.id, reason=data.reason, details=data.details.strip(),
                status="open", resolution_note="", created_at=datetime.now(UTC))
        .on_conflict_do_update(
            index_elements=["component_id", "reporter_id"],
            set_={"reason": data.reason, "details": data.details.strip(), "status": "open", "resolved_at": None,
                  "resolved_by_id": None, "resolution_note": "", "created_at": datetime.now(UTC)},
        )
        .returning(ComponentReport.id)
    )
    report_id = db.scalar(stmt)

    threshold = get_settings().auto_flag_reports
    if threshold and comp.status == "community":
        open_count = db.scalar(select(func.count()).select_from(ComponentReport)
                               .where(ComponentReport.component_id == comp.id, ComponentReport.status == "open"))
        if open_count >= threshold:
            comp.status = "flagged"
    db.commit()
    r = db.get(ComponentReport, report_id)
    return ReportOut(id=r.id, reason=r.reason, details=r.details, status=r.status, created_at=r.created_at)


def _latest_warnings(db, comps: list[Component]) -> dict[uuid.UUID, list[str]]:
    if not comps:
        return {}
    rows = db.execute(
        select(ComponentVersion.component_id, ComponentVersion.warnings)
        .join(Component, Component.id == ComponentVersion.component_id)
        .where(ComponentVersion.component_id.in_([c.id for c in comps]), ComponentVersion.version == Component.latest_version)
    )
    return {r.component_id: [w if isinstance(w, str) else w.get("message", str(w)) for w in r.warnings] for r in rows}


def _item(c: Component, warnings: dict, reports: list[ComponentReport]) -> dict:
    return {
        "slug": c.slug, "name": c.name, "author": c.author.username, "status": c.status,
        "latest_version": c.latest_version or "", "warnings": warnings.get(c.id, []),
        "open_reports": [
            {"id": r.id, "reason": r.reason, "details": r.details, "reporter": r.reporter.username, "created_at": r.created_at}
            for r in reports
        ],
    }


@router.get("/api/moderation/queue", response_model=ModerationQueue)
def queue(db: DB, _: User = Depends(require_maintainer)):
    open_reports = db.scalars(
        select(ComponentReport)
        .options(selectinload(ComponentReport.reporter), selectinload(ComponentReport.component).selectinload(Component.author))
        .where(ComponentReport.status == "open")
        .order_by(ComponentReport.created_at)
        .limit(500)
    ).all()
    by_component: dict[uuid.UUID, list[ComponentReport]] = {}
    for r in open_reports:
        by_component.setdefault(r.component_id, []).append(r)
    reported = sorted({r.component_id: r.component for r in open_reports}.values(),
                      key=lambda c: (-len(by_component[c.id]), by_component[c.id][0].created_at))

    since = datetime.now(UTC) - timedelta(days=30)
    uses = (
        select(ComponentUse.component_id, func.count(func.distinct(ComponentUse.user_id)).label("n"))
        .where(ComponentUse.created_at >= since)
        .group_by(ComponentUse.component_id)
        .subquery()
    )
    candidates = db.scalars(
        select(Component)
        .options(selectinload(Component.author))
        .join(uses, uses.c.component_id == Component.id)
        .where(Component.status == "community", Component.visibility == "public", Component.author_id.is_not(None))
        .order_by(uses.c.n.desc(), Component.created_at)
        .limit(20)
    ).all()

    warnings = _latest_warnings(db, [*reported, *candidates])
    return {
        "reported": [_item(c, warnings, by_component[c.id]) for c in reported],
        "candidates": [_item(c, warnings, []) for c in candidates],
    }


@router.post("/api/moderation/reports/{report_id}/resolve", status_code=204)
def resolve(report_id: uuid.UUID, data: ResolveIn, db: DB, maintainer: User = Depends(require_maintainer)):
    r = db.get(ComponentReport, report_id)
    if r is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found")
    r.status = "resolved" if data.action == "resolve" else "dismissed"
    r.resolution_note = data.note.strip()
    r.resolved_by_id = maintainer.id
    r.resolved_at = datetime.now(UTC)
    if data.component_status:
        r.component.status = data.component_status
    db.commit()
