"""Code generation: manifest -> a complete, buildable project.

    from devfolio_api.services.codegen import generate, to_zip
    project = generate(manifest, "nextjs")
    zip_bytes = to_zip(project, root="my-portfolio")

Uploaded images: pass `assets` (id -> AssetBytes) and every `asset://` reference
in the manifest becomes a file under `public/media/`. Without it, references are
left as they are, which is what previews want after `assets.for_preview`.
"""
import io
import uuid
import zipfile
from collections.abc import Mapping

from .. import assets as asset_service
from . import nextjs, react_vite, vue_vite
from .common import CodegenError, Project

TARGETS = {"react-vite": react_vite.generate, "nextjs": nextjs.generate, "vue-vite": vue_vite.generate}

__all__ = ["CodegenError", "Project", "TARGETS", "generate", "to_zip"]


def generate(manifest: dict, target: str, assets: Mapping[uuid.UUID, asset_service.AssetBytes] | None = None) -> Project:
    try:
        builder = TARGETS[target]
    except KeyError:
        raise CodegenError(f"unknown target {target!r}; choose one of {', '.join(TARGETS)}") from None
    if assets is None:
        return builder(manifest)
    manifest, binary, warnings = asset_service.bundle(manifest, assets)
    _absolute_social_image(manifest)
    project = builder(manifest)
    project.binary.update(binary)
    project.warnings.extend(warnings)
    return project


def _absolute_social_image(manifest: dict) -> None:
    """Social cards need an absolute image URL. A bundled image only has one when the site URL is known."""
    seo = manifest.get("seo") or {}
    image = seo.get("image") or ""
    if not image.startswith("media/"):
        return
    site = (seo.get("site_url") or "").rstrip("/")
    absolute = f"{site}/{image}" if site else ""
    seo["image"] = absolute
    jsonld = seo.get("jsonld") or {}
    if str(jsonld.get("image", "")).startswith("media/"):
        if absolute:
            jsonld["image"] = absolute
        else:
            jsonld.pop("image", None)


def to_zip(project: Project, root: str) -> bytes:
    """Deterministic ZIP: sorted paths and a fixed timestamp, so the same release gives the same bytes."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        everything: dict[str, str | bytes] = {**project.files, **project.binary}
        for path in sorted(everything):
            info = zipfile.ZipInfo(f"{root}/{path}", date_time=(2020, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, everything[path])
    return buf.getvalue()
