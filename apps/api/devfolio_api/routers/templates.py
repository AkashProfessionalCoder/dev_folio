"""Templates: an ordered list of component versions plus design tokens."""
from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.orm import selectinload

from ..deps import DB, CurrentUser, OptionalUser
from ..models import Template
from ..schemas import TemplateIn, TemplateOut, TemplateVersionIn, ForkIn
from ..services import catalog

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
    query = query.order_by((Template.status == "official").desc(), Template.created_at.desc()).limit(limit)
    return [_out(db, t) for t in db.scalars(query)]


@router.post("", response_model=TemplateOut, status_code=201)
def create(data: TemplateIn, user: CurrentUser, db: DB):
    tpl = catalog.create_template(db, user, data)
    db.commit()
    return _out(db, tpl)


@router.get("/{slug}", response_model=TemplateOut)
def get(slug: str, db: DB, viewer: OptionalUser):
    return _out(db, catalog.get_template(db, slug, viewer))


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
