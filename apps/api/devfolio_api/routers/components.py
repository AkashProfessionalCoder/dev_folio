"""Community components: browse, create, version, fork, star, import."""
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Request, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import aliased, selectinload

from ..deps import DB, CurrentUser, OptionalUser, api_base
from ..models import Component, ComponentStar, ComponentUse, User
from ..schemas import (
    ComponentDetail,
    ComponentIn,
    ComponentPage,
    ComponentPreviewIn,
    ComponentVersionIn,
    ComponentVersionOut,
    ForkIn,
    InferPropsIn,
    PreviewOut,
    ShadcnImportIn,
)
from ..services import catalog
from ..services.codegen import CodegenError
from ..services.preview import component_preview
from ..services.props_infer import infer_props
from ..services.shadcn_import import ShadcnImportError, registry_item_to_component

router = APIRouter(prefix="/api/components", tags=["components"])


@router.get("", response_model=ComponentPage)
def list_components(
    db: DB,
    viewer: OptionalUser,
    q: str | None = Query(default=None, max_length=100),
    tag: str | None = Query(default=None, max_length=30),
    kind: str | None = None,
    framework: Literal["react", "vue"] | None = None,
    mine: bool = False,
    sort: Literal["popular", "new", "stars", "name"] = "popular",
    limit: int = Query(default=24, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    stars_sq = (
        select(ComponentStar.component_id, func.count().label("stars"))
        .group_by(ComponentStar.component_id)
        .subquery()
    )
    uses_sq = (
        select(ComponentUse.component_id, func.count(func.distinct(ComponentUse.user_id)).label("uses"))
        .group_by(ComponentUse.component_id)
        .subquery()
    )
    parent = aliased(Component)
    stars = func.coalesce(stars_sq.c.stars, 0)
    uses = func.coalesce(uses_sq.c.uses, 0)
    query = (
        select(Component, User, stars.label("stars"), uses.label("uses"), parent.slug)
        .join(User, User.id == Component.author_id)
        .outerjoin(stars_sq, stars_sq.c.component_id == Component.id)
        .outerjoin(uses_sq, uses_sq.c.component_id == Component.id)
        .outerjoin(parent, parent.id == Component.forked_from_id)
    )
    if mine:
        if viewer is None:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign in to see your components")
        query = query.where(Component.author_id == viewer.id)
    else:
        query = query.where(Component.visibility == "public", Component.status != "flagged")
    if q:
        like = f"%{q.strip()}%"
        query = query.where(or_(Component.name.ilike(like), Component.description.ilike(like), Component.slug.ilike(like)))
    if tag:
        query = query.where(Component.tags.contains([tag.lower()]))
    if kind:
        query = query.where(Component.kind == kind)
    if framework:
        query = query.where(Component.frameworks.contains([framework]))

    total = db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
    order = {
        "popular": (uses.desc(), stars.desc(), Component.created_at.desc()),
        "stars": (stars.desc(), Component.created_at.desc()),
        "new": (Component.created_at.desc(),),
        "name": (Component.name.asc(),),
    }[sort]
    # Official components first within the same score, so newcomers see reviewed code.
    rows = db.execute(query.order_by(*order[:1], (Component.status == "official").desc(), *order[1:]).limit(limit).offset(offset)).all()
    items = [
        catalog.component_summary(comp, author, {"stars": s, "uses": u}, forked_from=parent_slug)
        for comp, author, s, u, parent_slug in rows
    ]
    return {"items": items, "total": total or 0}


def _detail(db, comp: Component, viewer) -> dict:
    counts = catalog.component_counts(db, [comp.id])[comp.id]
    parent = db.get(Component, comp.forked_from_id) if comp.forked_from_id else None
    out = catalog.component_summary(comp, comp.author, counts, forked_from=parent.slug if parent else None)
    latest = catalog.latest_version(comp)
    out["versions"] = sorted((v.version for v in comp.versions), key=catalog._semver_key, reverse=True)
    out["latest"] = ComponentVersionOut.model_validate(latest) if latest else None
    out["starred_by_me"] = bool(
        viewer and db.scalar(select(ComponentStar.user_id).where(ComponentStar.user_id == viewer.id, ComponentStar.component_id == comp.id))
    )
    return out


@router.post("", response_model=ComponentDetail, status_code=201)
def create(data: ComponentIn, user: CurrentUser, db: DB):
    comp = catalog.create_component(db, user, data)
    db.commit()
    return _detail(db, comp, user)


@router.post("/infer-props")
def infer(data: InferPropsIn):
    """Read prop names from pasted source and suggest types and profile bindings. No AI involved."""
    return infer_props(data.source, data.framework)


@router.post("/preview", response_model=PreviewOut)
def preview_unsaved(data: ComponentPreviewIn, request: Request, user: CurrentUser):
    """Runnable project for code that isn't saved yet. Signed-in only, to keep it from being an open code relay."""
    try:
        return component_preview(data.framework, data.implementation.model_dump(), data.props,
                                 data.tokens.model_dump(exclude_none=True), api_base=api_base(request))
    except (CodegenError, ValueError) as exc:
        raise HTTPException(422, str(exc)) from exc


@router.post("/import/shadcn", response_model=ComponentDetail, status_code=201)
def import_shadcn(data: ShadcnImportIn, user: CurrentUser, db: DB):
    try:
        raw, warnings = registry_item_to_component(data.item, data.slug)
        payload = ComponentIn.model_validate(raw)
    except ShadcnImportError as exc:
        raise HTTPException(422, str(exc)) from exc
    except ValueError as exc:  # pydantic ValidationError is a ValueError
        raise HTTPException(422, f"the registry item doesn't fit: {exc}") from exc
    comp = catalog.create_component(db, user, payload)
    for w in warnings:
        comp.versions[-1].warnings = [*comp.versions[-1].warnings, {"code": "import", "message": w, "file": ""}]
    db.commit()
    return _detail(db, comp, user)


@router.get("/{slug}", response_model=ComponentDetail)
def get(slug: str, db: DB, viewer: OptionalUser):
    comp = db.scalar(
        select(Component).options(selectinload(Component.versions), selectinload(Component.author)).where(Component.slug == slug)
    )
    if comp is None or (comp.visibility == "private" and (viewer is None or viewer.id != comp.author_id)):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Component not found")
    return _detail(db, comp, viewer)


@router.get("/{slug}/versions/{version}", response_model=ComponentVersionOut)
def get_version(slug: str, version: str, db: DB, viewer: OptionalUser):
    comp = catalog.get_component(db, slug, viewer)
    ver = next((v for v in comp.versions if v.version == version), None)
    if ver is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Version not found")
    return ver


@router.get("/{slug}/preview", response_model=PreviewOut)
def preview(slug: str, db: DB, viewer: OptionalUser, response: Response, version: str | None = None,
            framework: Literal["react", "vue"] = "react"):
    comp = catalog.get_component(db, slug, viewer)
    ver = next((v for v in comp.versions if v.version == version), None) if version else catalog.latest_version(comp)
    if ver is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Version not found")
    if framework not in ver.implementations:
        raise HTTPException(422, f"this component has no {framework} implementation")
    # Versions never change, so a pinned version can be cached for a long time.
    response.headers["Cache-Control"] = "public, max-age=31536000, immutable" if version else "public, max-age=60"
    return component_preview(framework, ver.implementations[framework], ver.preview_props, name=comp.name, slug=comp.slug)


@router.post("/{slug}/versions", response_model=ComponentDetail, status_code=201)
def add_version(slug: str, data: ComponentVersionIn, user: CurrentUser, db: DB):
    comp = catalog.get_component(db, slug, user)
    if comp.author_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the author can publish versions; fork it to make your own")
    catalog.add_component_version(db, comp, data)
    db.commit()
    return _detail(db, comp, user)


@router.post("/{slug}/fork", response_model=ComponentDetail, status_code=201)
def fork(slug: str, data: ForkIn, user: CurrentUser, db: DB):
    source = catalog.get_component(db, slug, user)
    latest = catalog.latest_version(source)
    payload = ComponentIn.model_validate(
        {
            "slug": data.slug,
            "name": data.name or f"{source.name} (fork)",
            "description": source.description,
            "kind": source.kind,
            "tags": source.tags,
            "license": source.license,
            "version": {
                "version": "1.0.0",
                "props_schema": latest.props_schema,
                "implementations": latest.implementations,
                "preview_props": latest.preview_props,
                "changelog": f"Forked from {source.slug}@{latest.version}.",
            },
        }
    )
    comp = catalog.create_component(db, user, payload, forked_from=source)
    comp.status = "community"
    db.commit()
    return _detail(db, comp, user)


@router.put("/{slug}/star", status_code=204)
def star(slug: str, user: CurrentUser, db: DB):
    comp = catalog.get_component(db, slug, user)
    if comp.author_id == user.id:
        # Same rule as uses on the leaderboard: an author's own vote doesn't count.
        raise HTTPException(422, "You can't star your own component")
    exists = db.get(ComponentStar, (user.id, comp.id))
    if not exists:
        db.add(ComponentStar(user_id=user.id, component_id=comp.id))
        db.commit()


@router.delete("/{slug}/star", status_code=204)
def unstar(slug: str, user: CurrentUser, db: DB):
    comp = catalog.get_component(db, slug, user)
    exists = db.get(ComponentStar, (user.id, comp.id))
    if exists:
        db.delete(exists)
        db.commit()


@router.put("/{slug}/status", status_code=204)
def set_status(slug: str, value: Literal["community", "official", "flagged"], user: CurrentUser, db: DB):
    """Maintainers mark reviewed components official, or hide flagged ones."""
    if user.role != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only maintainers can change a component's status")
    comp = catalog.get_component(db, slug, user)
    comp.status = value
    db.commit()
