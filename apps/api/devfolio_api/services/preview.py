"""Small, runnable projects for in-browser previews of one component or one template.

Previews reuse the real code generator, so what you see in the builder is what
the exported site does.
"""
import json
from pathlib import Path

from . import assets
from .codegen import generate
from .resolver import build_manifest

SAMPLE_PROFILE = json.loads((Path(__file__).resolve().parents[1] / "sample_profile.json").read_text())
_TARGET = {"react": "react-vite", "vue": "vue-vite"}


def component_preview(framework: str, implementation: dict, props: dict, tokens: dict | None = None,
                      name: str = "Preview", slug: str = "preview-component", api_base: str = "") -> dict:
    """One section, filled with `props` (no profile binding, so the author sees exactly their sample data)."""
    loaded = {
        "component": {"id": "preview", "slug": slug, "name": name, "license": "MIT", "author": "you"},
        "version": {"id": "preview", "version": "0.0.0",
                    "props_schema": {"props": []}, "implementations": {framework: implementation}},
    }
    manifest = build_manifest(
        portfolio={"name": name, "slug": "preview", "owner": "you", "overrides": {}},
        template={"slug": "preview", "version": "0.0.0",
                  "sections": [{"id": "preview", "component": slug, "version": "0.0.0", "props": props, "bindings": {}}],
                  "tokens": tokens or {}},
        profile={}, load_version=lambda s, v: loaded, target=_TARGET[framework],
    )
    project = generate(assets.for_preview(manifest, api_base), _TARGET[framework])
    return {"target": project.target, "files": project.files,
            "dependencies": {**project.dependencies, **project.dev_dependencies}, "warnings": project.warnings}


def template_preview(template: dict, load_version, framework: str = "react", profile: dict | None = None,
                     api_base: str = "") -> dict:
    manifest = build_manifest(
        portfolio={"name": "Preview", "slug": "preview", "owner": "demo", "overrides": {}},
        template=template, profile=profile or SAMPLE_PROFILE, load_version=load_version, target=_TARGET[framework],
    )
    project = generate(assets.for_preview(manifest, api_base), _TARGET[framework])
    return {"target": project.target, "files": project.files,
            "dependencies": {**project.dependencies, **project.dev_dependencies}, "warnings": project.warnings}
