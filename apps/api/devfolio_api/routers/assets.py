"""Uploaded images.

    POST   /api/assets            upload one image (multipart field "file")
    GET    /api/assets            list mine, newest first
    GET    /api/assets/{id}       the image bytes (public, cached forever)
    DELETE /api/assets/{id}       delete one of mine

Put the returned `ref` (asset://<id>) in a profile field or an image prop.
Exports copy the image into the generated project; see services/assets.py.
"""
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, Response, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import undefer

from ..config import get_settings
from ..deps import DB, CurrentUser, api_base
from ..models import Asset
from ..ratelimit import upload_limiter
from ..schemas import AssetOut
from ..services import assets as asset_service

router = APIRouter(prefix="/api/assets", tags=["assets"])


def asset_out(a: Asset, request: Request) -> dict:
    return {
        "id": a.id,
        "ref": asset_service.reference(a.id),
        "url": f"{api_base(request)}/api/assets/{a.id}",
        "filename": a.filename,
        "content_type": a.content_type,
        "size": a.size,
        "created_at": a.created_at,
    }


@router.post("", response_model=AssetOut, status_code=201, dependencies=[Depends(upload_limiter)])
async def upload(request: Request, user: CurrentUser, db: DB, file: Annotated[UploadFile, File()]):
    settings = get_settings()
    # Read one byte past the limit so a large file is refused without reading all of it.
    data = await file.read(settings.max_asset_bytes + 1)
    if not data:
        raise HTTPException(422, "The file is empty")
    if len(data) > settings.max_asset_bytes:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, f"Images can be up to {settings.max_asset_bytes // 1_000_000} MB")
    content_type = asset_service.sniff(data)
    if content_type is None:
        raise HTTPException(415, "Upload a PNG, JPEG, WebP, GIF or AVIF image")

    digest = asset_service.sha256(data)
    existing = db.scalar(select(Asset).where(Asset.owner_id == user.id, Asset.sha256 == digest))
    if existing:  # the same image again: hand back the one we have
        return asset_out(existing, request)

    used = db.scalar(select(func.coalesce(func.sum(Asset.size), 0)).where(Asset.owner_id == user.id)) or 0
    if used + len(data) > settings.max_asset_bytes_per_user:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "You've used all your image space. Delete some images first.")

    name = (file.filename or "").rsplit("/", 1)[-1][:200]
    asset = Asset(owner_id=user.id, filename=name, content_type=content_type, size=len(data), sha256=digest, data=data)
    db.add(asset)
    db.commit()
    return asset_out(asset, request)


@router.get("", response_model=list[AssetOut])
def list_mine(request: Request, user: CurrentUser, db: DB, limit: int = Query(default=100, le=500)):
    rows = db.scalars(select(Asset).where(Asset.owner_id == user.id).order_by(Asset.created_at.desc()).limit(limit))
    return [asset_out(a, request) for a in rows]


@router.get("/{asset_id}", response_class=Response, responses={200: {"content": {"image/*": {}}}})
def get_image(asset_id: uuid.UUID, db: DB):
    """Public on purpose: previews and the editor load images with a plain <img>."""
    asset = db.scalar(select(Asset).options(undefer(Asset.data)).where(Asset.id == asset_id))
    if asset is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Image not found")
    return Response(
        asset.data,
        media_type=asset.content_type,
        headers={
            # Ids never get new bytes, so the image can be cached for good.
            "Cache-Control": "public, max-age=31536000, immutable",
            "ETag": f'"{asset.sha256}"',
            # Images only: nothing here may run script, even if a browser guessed the type wrong.
            "Content-Security-Policy": "default-src 'none'; sandbox",
            "Cross-Origin-Resource-Policy": "cross-origin",
        },
    )


@router.delete("/{asset_id}", status_code=204)
def delete(asset_id: uuid.UUID, user: CurrentUser, db: DB):
    """Releases that used the image still export, without it (with a warning)."""
    asset = db.scalar(select(Asset).where(Asset.id == asset_id, Asset.owner_id == user.id))
    if asset is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Image not found")
    db.delete(asset)
    db.commit()
    return Response(status_code=204)
