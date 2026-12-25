"""Turn a shadcn registry item (pasted JSON) into a Devfolio component.

Registry item format: https://ui.shadcn.com/docs/registry/registry-item-json
We take the files, npm dependencies and metadata. Items that depend on other
registry items (registryDependencies such as "button") are imported with a
warning, because those primitives must be added as components too.
"""
import re

from .props_infer import infer_props

_ENTRY_TYPES = ("registry:component", "registry:block", "registry:ui", "registry:example", "registry:page")


def _slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")[:80] or "imported-component"


def _common_prefix(paths: list[str]) -> str:
    split = [p.split("/")[:-1] for p in paths]
    prefix: list[str] = []
    for parts in zip(*split, strict=False):
        if all(p == parts[0] for p in parts):
            prefix.append(parts[0])
        else:
            break
    return "/".join(prefix) + "/" if prefix else ""


def _parse_dependency(dep: str) -> tuple[str, str]:
    """'motion@^12' -> ('motion', '^12'); '@radix-ui/react-slot' -> (name, 'latest')."""
    if dep.startswith("@"):
        scope_end = dep.find("/")
        at = dep.find("@", scope_end)
    else:
        at = dep.find("@")
    if at > 0:
        return dep[:at], dep[at + 1:] or "latest"
    return dep, "latest"


class ShadcnImportError(ValueError):
    pass


def registry_item_to_component(item: dict, slug: str | None = None) -> tuple[dict, list[str]]:
    """Return (ComponentIn-shaped dict, warnings)."""
    files = item.get("files") or []
    if not isinstance(files, list) or not files:
        raise ShadcnImportError("the registry item has no files")
    if any(not isinstance(f, dict) or not f.get("content") for f in files):
        raise ShadcnImportError(
            "every file needs its content inline; build the registry item with `shadcn build` first"
        )
    paths = [f["path"] for f in files]
    prefix = _common_prefix(paths)
    out_files = [{"path": f["path"][len(prefix):], "content": f["content"]} for f in files]

    entry = next(
        (f["path"][len(prefix):] for f in files if f.get("type") in _ENTRY_TYPES and f["path"].endswith((".tsx", ".jsx"))),
        next((p for p in (x["path"] for x in out_files) if p.endswith((".tsx", ".jsx"))), out_files[0]["path"]),
    )
    deps = dict(_parse_dependency(d) for d in item.get("dependencies") or [])
    warnings: list[str] = []
    if item.get("registryDependencies"):
        warnings.append(
            "depends on other registry items that are not included: " + ", ".join(item["registryDependencies"])
        )
    uses_tailwind = any(re.search(r'className=["{`][^"]*\b(flex|grid|p-\d|text-|bg-)', f["content"]) for f in out_files)
    if any("@/lib/utils" in f["content"] for f in out_files):
        deps.setdefault("clsx", "^2.1.1")
        deps.setdefault("tailwind-merge", "^3.0.0")

    entry_source = next(f["content"] for f in out_files if f["path"] == entry)
    props_schema = infer_props(entry_source, "react")
    props_schema.pop("found", None)

    name = item.get("title") or item.get("name") or "Imported component"
    component = {
        "slug": slug or _slugify(item.get("name") or name),
        "name": name,
        "description": item.get("description", "")[:2000],
        "kind": "block" if item.get("type") == "registry:block" else "section",
        "tags": ["shadcn", *(item.get("categories") or [])][:12],
        "license": "MIT",
        "visibility": "public",
        "version": {
            "version": "1.0.0",
            "props_schema": props_schema,
            "implementations": {
                "react": {
                    "entry": entry,
                    "files": out_files,
                    "dependencies": deps,
                    "styling": "tailwind" if uses_tailwind else "css",
                }
            },
            "preview_props": {},
            "changelog": "Imported from a shadcn registry item.",
        },
    }
    return component, warnings
