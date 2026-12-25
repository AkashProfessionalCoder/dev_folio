"""Portfolios: a user's site. Preview it, publish numbered releases, export or deploy them."""
import uuid

from fastapi import APIRouter, HTTPException, Query, Request, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from ..config import get_settings
from ..deps import DB, CurrentUser, api_base
from ..models import Asset, ComponentUse, DeployTarget, Portfolio, Release, TemplateVersion, User
from ..schemas import (
    DeployTargetIn,
    PortfolioIn,
    PortfolioOut,
    PortfolioPatch,
    PreviewOut,
    PublishStatusOut,
    ReleaseIn,
    ReleaseOut,
    Target,
)
from ..security import EncryptionUnavailable, decrypt_secret, encrypt_secret
from ..services import assets as asset_service
from ..services import catalog
from ..services.codegen import CodegenError, generate, to_zip
from ..services.github_publish import GitHubPublisher, PublishError
from ..services.resolver import ResolveError, build_manifest, content_fingerprint

router = APIRouter(prefix="/api/portfolios", tags=["portfolios"])


def _own(db, user: User, portfolio_id: uuid.UUID) -> Portfolio:
    p = db.scalar(
        select(Portfolio)
        .options(selectinload(Portfolio.template_version).selectinload(TemplateVersion.template),
                 selectinload(Portfolio.deploy_target))
        .where(Portfolio.id == portfolio_id, Portfolio.user_id == user.id)
    )
    if p is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Portfolio not found")
    return p


def _out(db, p: Portfolio) -> dict:
    tv = p.template_version
    latest = db.scalar(select(func.max(Release.number)).where(Release.portfolio_id == p.id))
    dt = p.deploy_target
    return {
        "id": p.id,
        "name": p.name,
        "slug": p.slug,
        "target": p.target,
        "template": tv.template.slug,
        "template_version": tv.version,
        "overrides": p.overrides,
        "deploy_target": (
            {"provider": dt.provider, "repo_owner": dt.repo_owner, "repo_name": dt.repo_name, "branch": dt.branch}
            if dt
            else None
        ),
        "latest_release": latest,
        "updated_at": p.updated_at,
    }


def _site_url(p: Portfolio) -> str:
    """Where GitHub Pages will serve the site, used for canonical URLs and the sitemap."""
    dt = p.deploy_target
    if not dt:
        return ""
    if dt.repo_name.lower() == f"{dt.repo_owner.lower()}.github.io":
        return f"https://{dt.repo_owner.lower()}.github.io"
    return f"https://{dt.repo_owner.lower()}.github.io/{dt.repo_name}"


def _manifest(db, user: User, p: Portfolio, target: str, release_number: int | None = None) -> dict:
    tv = p.template_version
    overrides = dict(p.overrides or {})
    meta = dict(overrides.get("meta") or {})
    meta.setdefault("site_url", _site_url(p))
    overrides["meta"] = meta
    profile = user.profile.data if user.profile else {}
    try:
        return build_manifest(
            portfolio={"name": p.name, "slug": p.slug, "owner": user.username, "overrides": overrides},
            template={"slug": tv.template.slug, "version": tv.version, "sections": tv.sections, "tokens": tv.tokens},
            profile=profile,
            load_version=lambda slug, version: catalog.load_version_dict(db, slug, version),
            target=target,
            release_number=release_number,
        )
    except ResolveError as exc:
        raise HTTPException(422, str(exc)) from exc


def _generate(manifest: dict, target: str, db=None):
    """Generate a project. With `db`, uploaded images are copied into it (exports and deploys)."""
    try:
        return generate(manifest, target, assets=load_assets(db, manifest) if db is not None else None)
    except (CodegenError, ValueError) as exc:
        raise HTTPException(422, str(exc)) from exc


def load_assets(db, manifest: dict) -> dict[uuid.UUID, asset_service.AssetBytes]:
    """The bytes of every image the manifest references, in one query."""
    ids = asset_service.collect_ids(manifest)
    if not ids:
        return {}
    rows = db.execute(select(Asset.id, Asset.content_type, Asset.data).where(Asset.id.in_(ids)))
    return {r.id: asset_service.AssetBytes(r.content_type, r.data) for r in rows}


def _release_out(r: Release) -> dict:
    return {
        "id": r.id,
        "number": r.number,
        "notes": r.notes,
        "target": r.target,
        "deploy_status": r.deploy_status,
        "deploy_commit_sha": r.deploy_commit_sha,
        "deploy_error": r.deploy_error,
        "created_at": r.created_at,
        "components": [
            {"section": s["id"], "slug": s["component"]["slug"], "version": s["component"]["version"],
             "author": s["component"]["author"]}
            for s in r.manifest["sections"]
        ],
    }


# ---------------------------------------------------------------- CRUD


@router.get("", response_model=list[PortfolioOut])
def list_mine(user: CurrentUser, db: DB):
    rows = db.scalars(
        select(Portfolio)
        .options(selectinload(Portfolio.template_version).selectinload(TemplateVersion.template),
                 selectinload(Portfolio.deploy_target))
        .where(Portfolio.user_id == user.id)
        .order_by(Portfolio.updated_at.desc())
    )
    return [_out(db, p) for p in rows]


@router.post("", response_model=PortfolioOut, status_code=201)
def create(data: PortfolioIn, user: CurrentUser, db: DB):
    if db.scalar(select(Portfolio.id).where(Portfolio.user_id == user.id, Portfolio.slug == data.slug)):
        raise HTTPException(status.HTTP_409_CONFLICT, "You already have a portfolio with that slug")
    tpl = catalog.get_template(db, data.template, user)
    tv = catalog.template_version(db, tpl, data.template_version)
    p = Portfolio(user_id=user.id, name=data.name, slug=data.slug, template_version=tv, target=data.target, overrides={})
    db.add(p)
    db.commit()
    return _out(db, _own(db, user, p.id))


@router.get("/{portfolio_id}", response_model=PortfolioOut)
def get(portfolio_id: uuid.UUID, user: CurrentUser, db: DB):
    return _out(db, _own(db, user, portfolio_id))


@router.patch("/{portfolio_id}", response_model=PortfolioOut)
def patch(portfolio_id: uuid.UUID, data: PortfolioPatch, user: CurrentUser, db: DB):
    p = _own(db, user, portfolio_id)
    if data.name is not None:
        p.name = data.name
    if data.target is not None:
        p.target = data.target
    if data.overrides is not None:
        _check_section_components(db, user, data.overrides)
        p.overrides = data.overrides.model_dump(exclude_none=True)
    if data.template is not None or data.template_version is not None:
        tpl = catalog.get_template(db, data.template or p.template_version.template.slug, user)
        p.template_version = catalog.template_version(db, tpl, data.template_version)
    db.commit()
    return _out(db, _own(db, user, portfolio_id))


def _check_section_components(db, user, overrides) -> None:
    """Added and swapped sections may use any public component, or the owner's own private ones."""
    pins = [*overrides.added, *overrides.swaps.values()]
    for pin in pins:
        comp = catalog.get_component(db, pin.component, user)  # 404 for a missing or someone else's private one
        if pin.version not in {v.version for v in comp.versions}:
            raise HTTPException(422, f"{pin.component} has no version {pin.version}")


@router.delete("/{portfolio_id}", status_code=204)
def delete(portfolio_id: uuid.UUID, user: CurrentUser, db: DB):
    db.delete(_own(db, user, portfolio_id))
    db.commit()


# ---------------------------------------------------------------- preview and export


@router.get("/{portfolio_id}/preview", response_model=PreviewOut)
def preview(portfolio_id: uuid.UUID, request: Request, user: CurrentUser, db: DB, target: Target | None = None):
    """The generated project for the current draft, used by the in-browser preview."""
    p = _own(db, user, portfolio_id)
    target = target or p.target
    # Images stay on this API in previews, so the files stay small text.
    manifest = asset_service.for_preview(_manifest(db, user, p, target), api_base(request))
    project = _generate(manifest, target)
    deps = {**project.dependencies, **project.dev_dependencies}
    return {"target": target, "files": project.files, "dependencies": deps, "warnings": project.warnings}


@router.get("/{portfolio_id}/export")
def export_draft(portfolio_id: uuid.UUID, user: CurrentUser, db: DB, target: Target | None = None):
    p = _own(db, user, portfolio_id)
    target = target or p.target
    project = _generate(_manifest(db, user, p, target), target, db)
    return _zip_response(project, f"{p.slug}-draft-{target}")


def _zip_response(project, name: str) -> Response:
    return Response(
        to_zip(project, root=name),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{name}.zip"'},
    )


# ---------------------------------------------------------------- releases


@router.get("/{portfolio_id}/releases", response_model=list[ReleaseOut])
def list_releases(portfolio_id: uuid.UUID, user: CurrentUser, db: DB, limit: int = Query(default=50, le=200)):
    p = _own(db, user, portfolio_id)
    rows = db.scalars(select(Release).where(Release.portfolio_id == p.id).order_by(Release.number.desc()).limit(limit))
    return [_release_out(r) for r in rows]


def _latest_release(db, p: Portfolio) -> Release | None:
    return db.scalar(select(Release).where(Release.portfolio_id == p.id).order_by(Release.number.desc()).limit(1))


def _nothing_changed(latest: Release, p: Portfolio) -> str:
    again = " To push it to GitHub again, use Push again on that release." if p.deploy_target else ""
    return f"Nothing has changed since v{latest.number}, so there's nothing new to publish.{again}"


@router.get("/{portfolio_id}/publish-status", response_model=PublishStatusOut)
def publish_status(portfolio_id: uuid.UUID, user: CurrentUser, db: DB):
    """Whether the draft differs from the latest release, so the editor can say so before anyone presses Publish."""
    p = _own(db, user, portfolio_id)
    latest = _latest_release(db, p)
    if latest is None:
        return {"latest_release": None, "changed": True}
    current = _manifest(db, user, p, p.target, release_number=latest.number)
    return {"latest_release": latest.number, "changed": content_fingerprint(latest.manifest) != content_fingerprint(current)}


@router.post("/{portfolio_id}/releases", response_model=ReleaseOut, status_code=201)
def publish(portfolio_id: uuid.UUID, data: ReleaseIn, user: CurrentUser, db: DB):
    """Freeze the current draft into release vN, count component uses, and deploy if a repo is connected."""
    p = _own(db, user, portfolio_id)
    # Lock the portfolio row so two publishes can't take the same number.
    db.execute(select(Portfolio.id).where(Portfolio.id == p.id).with_for_update())
    latest = _latest_release(db, p)
    number = (latest.number if latest else 0) + 1
    manifest = _manifest(db, user, p, p.target, release_number=number)
    if latest and content_fingerprint(latest.manifest) == content_fingerprint(manifest):
        raise HTTPException(status.HTTP_409_CONFLICT, _nothing_changed(latest, p))
    project = _generate(manifest, p.target, db)  # fail before saving if it can't build

    release = Release(portfolio_id=p.id, number=number, notes=data.notes, target=p.target, manifest=manifest)
    db.add(release)
    db.flush()
    seen = set()
    for s in manifest["sections"]:
        cid = uuid.UUID(s["component"]["component_id"])
        if cid in seen:
            continue
        seen.add(cid)
        db.add(ComponentUse(component_id=cid, component_version_id=uuid.UUID(s["component"]["version_id"]),
                            release_id=release.id, user_id=user.id))
    db.commit()

    if data.deploy and p.deploy_target:
        _deploy(db, p, release, project)
    return _release_out(release)


@router.get("/{portfolio_id}/releases/{number}/export")
def export_release(portfolio_id: uuid.UUID, number: int, user: CurrentUser, db: DB, target: Target | None = None):
    """Download any past release. Another target can be chosen: same content, other framework."""
    p = _own(db, user, portfolio_id)
    r = db.scalar(select(Release).where(Release.portfolio_id == p.id, Release.number == number))
    if r is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Release not found")
    target = target or r.target
    project = _generate({**r.manifest, "target": target}, target, db)
    return _zip_response(project, f"{p.slug}-v{number}-{target}")


@router.post("/{portfolio_id}/releases/{number}/rollback", response_model=ReleaseOut, status_code=201)
def rollback(portfolio_id: uuid.UUID, number: int, user: CurrentUser, db: DB):
    """Make an older release current again by publishing its exact content as a new release.

    History only grows (v5 can be "rolled back to v3"), the draft isn't touched, and the
    site is redeployed when a repository is connected. Component uses aren't counted
    again, because nothing new was shipped.
    """
    p = _own(db, user, portfolio_id)
    db.execute(select(Portfolio.id).where(Portfolio.id == p.id).with_for_update())
    old = db.scalar(select(Release).where(Release.portfolio_id == p.id, Release.number == number))
    if old is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Release not found")
    newest = _latest_release(db, p)
    if newest.number == number or content_fingerprint(newest.manifest) == content_fingerprint(old.manifest):
        raise HTTPException(status.HTTP_409_CONFLICT, f"v{newest.number} already has the same content as v{number}.")
    latest = newest.number
    manifest = {**old.manifest, "release": {**old.manifest.get("release", {}), "number": latest + 1, "rolled_back_from": number}}
    release = Release(portfolio_id=p.id, number=latest + 1, notes=f"Rolled back to v{number}", target=old.target, manifest=manifest)
    db.add(release)
    db.commit()
    if p.deploy_target:
        _deploy(db, p, release, _generate(manifest, old.target, db))
    return _release_out(release)


@router.post("/{portfolio_id}/releases/{number}/deploy", response_model=ReleaseOut)
def redeploy(portfolio_id: uuid.UUID, number: int, user: CurrentUser, db: DB):
    """Push an older release again: this is how you roll back."""
    p = _own(db, user, portfolio_id)
    if not p.deploy_target:
        raise HTTPException(status.HTTP_409_CONFLICT, "Connect a GitHub repository first")
    r = db.scalar(select(Release).where(Release.portfolio_id == p.id, Release.number == number))
    if r is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Release not found")
    _deploy(db, p, r, _generate(r.manifest, r.target, db))
    return _release_out(r)


def _deploy(db, p: Portfolio, release: Release, project) -> None:
    dt = p.deploy_target
    try:
        token = decrypt_secret(dt.token_encrypted)
        with GitHubPublisher(token, api_url=get_settings().github_api_url) as gh:
            result = gh.publish(
                owner=dt.repo_owner,
                repo=dt.repo_name,
                branch=dt.branch,
                files=project.files,
                binary=project.binary,
                message=f"Publish release v{release.number} from Devfolio\n\n{release.notes}".strip(),
            )
        release.deploy_status, release.deploy_commit_sha, release.deploy_error = "pushed", result.commit_sha, None
    except (PublishError, EncryptionUnavailable) as exc:
        release.deploy_status, release.deploy_error = "failed", str(exc)
    db.commit()


# ---------------------------------------------------------------- deploy target


@router.put("/{portfolio_id}/deploy-target", response_model=PortfolioOut)
def set_deploy_target(portfolio_id: uuid.UUID, data: DeployTargetIn, user: CurrentUser, db: DB):
    p = _own(db, user, portfolio_id)
    try:
        token = encrypt_secret(data.token)
    except EncryptionUnavailable as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "This server isn't set up to store tokens (ENCRYPTION_KEY)") from exc
    if p.deploy_target:
        dt = p.deploy_target
        dt.repo_owner, dt.repo_name, dt.branch, dt.token_encrypted = data.repo_owner, data.repo_name, data.branch, token
    else:
        db.add(DeployTarget(portfolio_id=p.id, repo_owner=data.repo_owner, repo_name=data.repo_name,
                            branch=data.branch, token_encrypted=token))
    db.commit()
    db.expire_all()
    return _out(db, _own(db, user, portfolio_id))


@router.delete("/{portfolio_id}/deploy-target", status_code=204)
def remove_deploy_target(portfolio_id: uuid.UUID, user: CurrentUser, db: DB):
    p = _own(db, user, portfolio_id)
    if p.deploy_target:
        db.delete(p.deploy_target)
        db.commit()
