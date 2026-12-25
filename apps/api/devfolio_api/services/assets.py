"""Uploaded images: validation, and how `asset://` references become real files.

A user uploads an image once and gets back a reference like
``asset://3f0c...``. That reference is what goes into the profile, a template's
props or a portfolio's overrides, so it survives in frozen release manifests.

* In a preview it becomes an absolute URL served by this API
  (``https://api.example.com/api/assets/<id>``), so the cross-origin preview
  iframe can load it.
* In an export it becomes a file inside the project, ``public/media/<hash>.<ext>``,
  referenced as ``media/<hash>.<ext>``. The path is relative, so it works on a
  root domain and under a GitHub Pages project path alike, and the hash makes it
  safe to cache forever.

Codegen stays pure: it gets the bytes handed in and never touches the database.
"""
from __future__ import annotations

import hashlib
import re
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

ASSET_RE = re.compile(r"^asset://([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$")

# Raster formats only. SVG is refused because it can carry script and would be
# served from the API's own origin.
_SIGNATURES: list[tuple[str, str, Callable[[bytes], bool]]] = [
    ("image/png", "png", lambda b: b.startswith(b"\x89PNG\r\n\x1a\n")),
    ("image/jpeg", "jpg", lambda b: b.startswith(b"\xff\xd8\xff")),
    ("image/gif", "gif", lambda b: b[:6] in (b"GIF87a", b"GIF89a")),
    ("image/webp", "webp", lambda b: b[:4] == b"RIFF" and b[8:12] == b"WEBP"),
    ("image/avif", "avif", lambda b: b[4:8] == b"ftyp" and b[8:12] in (b"avif", b"avis")),
]
EXTENSIONS = {ct: ext for ct, ext, _ in _SIGNATURES}


@dataclass(frozen=True)
class AssetBytes:
    content_type: str
    data: bytes


def sniff(data: bytes) -> str | None:
    """The image type from the file's first bytes, never from its name or the client's claim."""
    for content_type, _ext, matches in _SIGNATURES:
        if matches(data[:16]):
            return content_type
    return None


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def reference(asset_id: uuid.UUID | str) -> str:
    return f"asset://{asset_id}"


def _walk(value: Any, fn: Callable[[str], str | None]) -> Any:
    if isinstance(value, str):
        m = ASSET_RE.match(value)
        if m:
            replacement = fn(m.group(1))
            return value if replacement is None else replacement
        return value
    if isinstance(value, Mapping):
        return {k: _walk(v, fn) for k, v in value.items()}
    if isinstance(value, list):
        return [_walk(v, fn) for v in value]
    return value


def collect_ids(value: Any) -> set[uuid.UUID]:
    """Every asset id referenced anywhere in a JSON-like value."""
    found: set[uuid.UUID] = set()

    def note(asset_id: str) -> None:
        found.add(uuid.UUID(asset_id))

    _walk(value, lambda a: note(a))
    return found


def for_preview(manifest: dict, api_base: str) -> dict:
    """Point every reference at this API so the preview iframe can load it."""
    base = api_base.rstrip("/")
    return _walk(manifest, lambda a: f"{base}/api/assets/{a}")


def bundle(manifest: dict, assets: Mapping[uuid.UUID, AssetBytes]) -> tuple[dict, dict[str, bytes], list[str]]:
    """Rewrite references to bundled files.

    Returns the rewritten manifest, the binary files to add to the project
    (path -> bytes) and warnings for references whose asset no longer exists.
    """
    files: dict[str, bytes] = {}
    warnings: list[str] = []

    def replace(asset_id: str) -> str:
        asset = assets.get(uuid.UUID(asset_id))
        if asset is None:
            warnings.append(f"image {asset_id} was deleted, so it was left out of this export")
            return ""
        name = f"{sha256(asset.data)[:16]}.{EXTENSIONS.get(asset.content_type, 'bin')}"
        files[f"public/media/{name}"] = asset.data
        return f"media/{name}"

    return _walk(manifest, replace), files, warnings
