"""Code generation: manifest -> a complete, buildable project.

    from devfolio_api.services.codegen import generate, to_zip
    project = generate(manifest, "nextjs")
    zip_bytes = to_zip(project, root="my-portfolio")
"""
import io
import zipfile

from . import nextjs, react_vite, vue_vite
from .common import CodegenError, Project

TARGETS = {"react-vite": react_vite.generate, "nextjs": nextjs.generate, "vue-vite": vue_vite.generate}

__all__ = ["CodegenError", "Project", "TARGETS", "generate", "to_zip"]


def generate(manifest: dict, target: str) -> Project:
    try:
        builder = TARGETS[target]
    except KeyError:
        raise CodegenError(f"unknown target {target!r}; choose one of {', '.join(TARGETS)}") from None
    return builder(manifest)


def to_zip(project: Project, root: str) -> bytes:
    """Deterministic ZIP: sorted paths and a fixed timestamp, so the same release gives the same bytes."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(project.files):
            info = zipfile.ZipInfo(f"{root}/{path}", date_time=(2020, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, project.files[path])
    return buf.getvalue()
