"""Read and write helpers for components and templates, shared by routers and the seed script."""
import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import (
    Component,
    ComponentStar,
    ComponentUse,
    ComponentVersion,
    Template,
    TemplateVersion,
    User,
)
from ..schemas import ComponentIn, ComponentVersionIn, TemplateIn, TemplateVersionIn
from .scanning import scan_implementations


def _semver_key(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in v.split("."))


# ---------------------------------------------------------------- components


def get_component(db: Session, slug: str, viewer: User | None = None) -> Component:
    comp = db.scalar(select(Component).where(Component.slug == slug))
    if comp is None or (comp.visibility == "private" and (viewer is None or viewer.id != comp.author_id)):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Component not found")
    return comp


def add_component_version(db: Session, comp: Component, data: ComponentVersionIn) -> ComponentVersion:
    existing = [v.version for v in comp.versions]
    if data.version in existing:
        raise HTTPException(status.HTTP_409_CONFLICT, f"version {data.version} already exists; versions are permanent")
    if existing and _semver_key(data.version) <= max(_semver_key(v) for v in existing):
        raise HTTPException(422, "a new version must be higher than the latest one")
    implementations = {fw: impl.model_dump() for fw, impl in data.implementations.items()}
    size = sum(len(f["content"]) for impl in implementations.values() for f in impl["files"])
    from ..config import get_settings

    if size > get_settings().max_component_bytes:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "component code is too large (200 KB limit)")
    version = ComponentVersion(
        component=comp,
        version=data.version,
        props_schema=data.props_schema.model_dump(exclude_none=True),
        implementations=implementations,
        preview_props=data.preview_props,
        warnings=scan_implementations(implementations),
        changelog=data.changelog,
    )
    db.add(version)
    comp.latest_version = data.version
    comp.frameworks = sorted(implementations)
    return version


def create_component(db: Session, author: User, data: ComponentIn, forked_from: Component | None = None) -> Component:
    if db.scalar(select(Component.id).where(Component.slug == data.slug)):
        raise HTTPException(status.HTTP_409_CONFLICT, f"the slug {data.slug!r} is taken")
    comp = Component(
        slug=data.slug,
        name=data.name,
        description=data.description,
        kind=data.kind,
        tags=data.tags,
        license=data.license,
        visibility=data.visibility,
        author=author,
        forked_from_id=forked_from.id if forked_from else None,
        status="official" if author.role == "admin" else "community",
    )
    db.add(comp)
    add_component_version(db, comp, data.version)
    return comp


def latest_version(comp: Component) -> ComponentVersion | None:
    if not comp.versions:
        return None
    return max(comp.versions, key=lambda v: _semver_key(v.version))


def component_counts(db: Session, ids: list[uuid.UUID]) -> dict[uuid.UUID, dict]:
    """Stars and distinct users, for many components in two grouped queries."""
    if not ids:
        return {}
    out = {i: {"stars": 0, "uses": 0} for i in ids}
    for cid, n in db.execute(
        select(ComponentStar.component_id, func.count()).where(ComponentStar.component_id.in_(ids)).group_by(ComponentStar.component_id)
    ):
        out[cid]["stars"] = n
    for cid, n in db.execute(
        select(ComponentUse.component_id, func.count(func.distinct(ComponentUse.user_id)))
        .where(ComponentUse.component_id.in_(ids))
        .group_by(ComponentUse.component_id)
    ):
        out[cid]["uses"] = n
    return out


def component_summary(comp: Component, author: User, counts: dict, forked_from: str | None = None) -> dict:
    return {
        "slug": comp.slug,
        "name": comp.name,
        "description": comp.description,
        "kind": comp.kind,
        "tags": comp.tags,
        "license": comp.license,
        "status": comp.status,
        "visibility": comp.visibility,
        "author": {"username": author.username, "display_name": author.display_name},
        "latest_version": comp.latest_version,
        "frameworks": comp.frameworks,
        "stars": counts.get("stars", 0),
        "uses": counts.get("uses", 0),
        "forked_from": forked_from,
        "created_at": comp.created_at,
    }


def load_version_dict(db: Session, slug: str, version: str) -> dict | None:
    """The resolver's loader: one query that joins component, version and author."""
    row = db.execute(
        select(Component, ComponentVersion, User)
        .join(ComponentVersion, ComponentVersion.component_id == Component.id)
        .join(User, User.id == Component.author_id)
        .where(Component.slug == slug, ComponentVersion.version == version)
    ).first()
    if row is None:
        return None
    comp, ver, user = row
    return {
        "component": {"id": comp.id, "slug": comp.slug, "name": comp.name, "license": comp.license, "author": user.username},
        "version": {
            "id": ver.id,
            "version": ver.version,
            "props_schema": ver.props_schema,
            "implementations": ver.implementations,
        },
    }


# ---------------------------------------------------------------- templates


def get_template(db: Session, slug: str, viewer: User | None = None) -> Template:
    tpl = db.scalar(select(Template).where(Template.slug == slug))
    if tpl is None or (tpl.visibility == "private" and (viewer is None or viewer.id != tpl.author_id)):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Template not found")
    return tpl


def check_sections_exist(db: Session, data: TemplateVersionIn) -> None:
    missing = [
        f"{s.component}@{s.version}"
        for s in data.sections
        if load_version_dict(db, s.component, s.version) is None
    ]
    if missing:
        raise HTTPException(422, "unknown component versions: " + ", ".join(missing))


def add_template_version(db: Session, tpl: Template, data: TemplateVersionIn) -> TemplateVersion:
    existing = [v.version for v in tpl.versions]
    if data.version in existing:
        raise HTTPException(status.HTTP_409_CONFLICT, f"version {data.version} already exists; versions are permanent")
    check_sections_exist(db, data)
    ver = TemplateVersion(
        template=tpl,
        version=data.version,
        sections=[s.model_dump() for s in data.sections],
        tokens=data.tokens.model_dump(exclude_none=True),
    )
    db.add(ver)
    tpl.latest_version = data.version
    return ver


def create_template(db: Session, author: User, data: TemplateIn, forked_from: Template | None = None) -> Template:
    if db.scalar(select(Template.id).where(Template.slug == data.slug)):
        raise HTTPException(status.HTTP_409_CONFLICT, f"the slug {data.slug!r} is taken")
    tpl = Template(
        slug=data.slug,
        name=data.name,
        description=data.description,
        visibility=data.visibility,
        author=author,
        forked_from_id=forked_from.id if forked_from else None,
        status="official" if author.role == "admin" else "community",
    )
    db.add(tpl)
    add_template_version(db, tpl, data.version)
    return tpl


def template_latest(tpl: Template) -> TemplateVersion | None:
    if not tpl.versions:
        return None
    return max(tpl.versions, key=lambda v: _semver_key(v.version))


def template_version(db: Session, tpl: Template, version: str | None) -> TemplateVersion:
    if version is None:
        ver = template_latest(tpl)
    else:
        ver = next((v for v in tpl.versions if v.version == version), None)
    if ver is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Template version not found")
    return ver


def template_out(tpl: Template, forked_from: str | None = None) -> dict:
    latest = template_latest(tpl)
    return {
        "slug": tpl.slug,
        "name": tpl.name,
        "description": tpl.description,
        "status": tpl.status,
        "author": {"username": tpl.author.username, "display_name": tpl.author.display_name},
        "versions": sorted((v.version for v in tpl.versions), key=_semver_key, reverse=True),
        "latest": latest,
        "forked_from": forked_from,
        "created_at": tpl.created_at,
    }
