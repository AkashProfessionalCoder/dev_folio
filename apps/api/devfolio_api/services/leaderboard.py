"""Weekly and monthly component leaderboards.

Score = 3 x uses + 2 x forks + 1 x star, counted inside the period.

* A use is a published release that ships the component. Each portfolio owner
  counts once per component per period, and an author's own use never counts.
* A fork counts when someone other than the author forks it.
* Only public components that aren't flagged appear.

Three grouped queries (uses, stars, forks) keep this to a few index scans, and
the result is small, so it can be cached at the edge for a few minutes.
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session, aliased

from ..models import Component, ComponentStar, ComponentUse, User

WEIGHTS = {"uses": 3, "forks": 2, "stars": 1}
PERIODS = {"week": timedelta(days=7), "month": timedelta(days=30), "all": None}


def period_start(period: str, now: datetime | None = None) -> datetime | None:
    delta = PERIODS[period]
    if delta is None:
        return None
    return (now or datetime.now(timezone.utc)) - delta


def compute(db: Session, period: str = "week", limit: int = 20, now: datetime | None = None) -> tuple[datetime | None, list[dict]]:
    since = period_start(period, now)

    uses_q = (
        select(ComponentUse.component_id, func.count(func.distinct(ComponentUse.user_id)).label("n"))
        .join(Component, Component.id == ComponentUse.component_id)
        .where(ComponentUse.user_id != Component.author_id)
        .group_by(ComponentUse.component_id)
    )
    stars_q = (
        select(ComponentStar.component_id, func.count().label("n"))
        .join(Component, Component.id == ComponentStar.component_id)
        .where(ComponentStar.user_id != Component.author_id)
        .group_by(ComponentStar.component_id)
    )
    fork = aliased(Component)
    forks_q = (
        select(fork.forked_from_id.label("component_id"), func.count().label("n"))
        .join(Component, Component.id == fork.forked_from_id)
        .where(and_(fork.forked_from_id.is_not(None), fork.author_id != Component.author_id))
        .group_by(fork.forked_from_id)
    )
    if since is not None:
        uses_q = uses_q.where(ComponentUse.created_at >= since)
        stars_q = stars_q.where(ComponentStar.created_at >= since)
        forks_q = forks_q.where(fork.created_at >= since)

    counts: dict = {}
    for key, query in (("uses", uses_q), ("stars", stars_q), ("forks", forks_q)):
        for component_id, n in db.execute(query):
            counts.setdefault(component_id, {"uses": 0, "stars": 0, "forks": 0})[key] = n

    if not counts:
        return since, []

    scored = sorted(
        ((cid, c, sum(WEIGHTS[k] * c[k] for k in WEIGHTS)) for cid, c in counts.items()),
        key=lambda t: (-t[2], -t[1]["uses"], -t[1]["stars"]),
    )
    ids = [cid for cid, _, _ in scored]
    rows = db.execute(
        select(Component, User)
        .join(User, User.id == Component.author_id)
        .where(Component.id.in_(ids), Component.visibility == "public", Component.status != "flagged")
    ).all()
    by_id = {comp.id: (comp, user) for comp, user in rows}

    entries = []
    for cid, c, score in scored:
        if cid not in by_id:
            continue
        comp, user = by_id[cid]
        entries.append(
            {
                "rank": len(entries) + 1,
                "slug": comp.slug,
                "name": comp.name,
                "author": {"username": user.username, "display_name": user.display_name},
                "score": score,
                **c,
            }
        )
        if len(entries) >= limit:
            break
    return since, entries
