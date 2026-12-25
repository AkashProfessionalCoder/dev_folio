"""Templates: an ordered list of component versions plus design tokens."""
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Request, Response, status
from sqlalchemy import or_, select
from sqlalchemy.orm import selectinload

from ..deps import DB, CurrentUser, OptionalUser, api_base
from ..models import Template
from ..schemas import ForkIn, PreviewOut, TemplateIn, TemplateOut, TemplatePreviewIn, TemplateVersionIn
from ..services import catalog
from ..services.codegen import CodegenError
from ..services.preview import SAMPLE_PROFILE, template_preview

router = APIRouter(prefix="/api/templates", tags=["templates"])


def _out(db, tpl: Template) -> dict:
    parent = db.get(Template, tpl.forked_from_id) if tpl.forked_from_id else None
    return catalog.template_out(tpl, parent.slug if parent else None)


@router.get("", response_model=list[TemplateOut])
def list_templates(db: DB, viewer: OptionalUser, mine: bool = False, limit: int = Query(default=50, ge=1, le=100)):
    query = select(Template).options(selectinload(Template.versions), selectinload(Template.author))
    if mine and viewer:
        query = query.where(Template.author_id == viewer.id)
    else:
        query = query.where(or_(Template.visibility == "public", Template.author_id == (viewer.id if viewer else None)))
        query = query.where(Template.status != "flagged")
    query = query.order_by((Template.status == "official").desc(), Template.created_at.asc(), Template.slug).limit(limit)
    return [_out(db, t) for t in db.scalars(query)]


@router.post("", response_model=TemplateOut, status_code=201)
def create(data: TemplateIn, user: CurrentUser, db: DB):
    tpl = catalog.create_template(db, user, data)
    db.commit()
    return _out(db, tpl)


@router.post("/preview", response_model=PreviewOut)
def preview_unsaved(data: TemplatePreviewIn, request: Request, user: CurrentUser, db: DB):
    """Preview a template being composed, filled with the author's own profile (or the sample one)."""
    profile = user.profile.data if user.profile and user.profile.data.get("basics", {}).get("summary") else SAMPLE_PROFILE
    template = {"slug": "draft", "version": "0.0.0", "sections": [s.model_dump() for s in data.sections],
                "tokens": data.tokens.model_dump(exclude_none=True)}
    try:
        return template_preview(template, lambda s, v: catalog.load_version_dict(db, s, v), data.framework, profile,
                                api_base=api_base(request))
    except (CodegenError, ValueError) as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/{slug}", response_model=TemplateOut)
def get(slug: str, db: DB, viewer: OptionalUser):
    return _out(db, catalog.get_template(db, slug, viewer))


@router.get("/{slug}/preview", response_model=PreviewOut)
def preview(slug: str, request: Request, db: DB, viewer: OptionalUser, response: Response, version: str | None = None,
            framework: Literal["react", "vue"] = "react"):
    """The template filled with a sample profile, for the gallery."""
    tpl = catalog.get_template(db, slug, viewer)
    tv = catalog.template_version(db, tpl, version)
    try:
        out = template_preview({"slug": tpl.slug, "version": tv.version, "sections": tv.sections, "tokens": tv.tokens},
                               lambda s, v: catalog.load_version_dict(db, s, v), framework, api_base=api_base(request))
    except (CodegenError, ValueError) as exc:
        raise HTTPException(422, str(exc)) from exc
    response.headers["Cache-Control"] = "public, max-age=300"
    return out


@router.post("/{slug}/versions", response_model=TemplateOut, status_code=201)
def add_version(slug: str, data: TemplateVersionIn, user: CurrentUser, db: DB):
    tpl = catalog.get_template(db, slug, user)
    if tpl.author_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the author can publish versions; fork it to make your own")
    catalog.add_template_version(db, tpl, data)
    db.commit()
    return _out(db, tpl)


@router.post("/{slug}/fork", response_model=TemplateOut, status_code=201)
def fork(slug: str, data: ForkIn, user: CurrentUser, db: DB):
    source = catalog.get_template(db, slug, user)
    latest = catalog.template_latest(source)
    payload = TemplateIn.model_validate(
        {
            "slug": data.slug,
            "name": data.name or f"{source.name} (fork)",
            "description": source.description,
            "version": {"version": "1.0.0", "sections": latest.sections, "tokens": latest.tokens},
        }
    )
    tpl = catalog.create_template(db, user, payload, forked_from=source)
    tpl.status = "community"
    db.commit()
    return _out(db, tpl)
