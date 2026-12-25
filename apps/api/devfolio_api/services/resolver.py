"""Resolve a portfolio into a self-contained manifest.

The manifest is the single input of the code generator. It pins the exact
code of every component, the resolved props of every section, the design
tokens and the SEO metadata, so a release can be rebuilt byte for byte later,
even if a component author changes or deletes their component.

Prop resolution order, per prop:
    1. the portfolio's own override   (overrides.props[section_id][prop])
    2. the template section's props   (sections[i].props[prop])
    3. the bound profile value        (bindings or the prop's "bind" path)
    4. the prop's default
"""
from collections.abc import Callable
from copy import deepcopy
from datetime import UTC, datetime
from typing import Any

from .urls import strip_unsafe

MANIFEST_SCHEMA = "devfolio/manifest@1"

DEFAULT_TOKENS: dict[str, Any] = {
    "colors": {
        "bg": "#0b0d12",
        "surface": "#141821",
        "text": "#e8eaf0",
        "muted": "#9aa3b2",
        "accent": "#7c5cff",
        "accent-2": "#22d3ee",
        "border": "#232a36",
    },
    "fonts": {
        "heading": "'Inter Tight', 'Inter', system-ui, sans-serif",
        "body": "'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif",
        "mono": "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace",
    },
    "radius": "14px",
    "motion": "full",
    "fonts_href": None,
}

_MISSING = object()


class ResolveError(ValueError):
    """Raised when a template points at a component version that doesn't exist."""


def get_path(data: Any, path: str | None) -> Any:
    """Read a dotted path such as "basics.location.city" or "projects.0.name"."""
    if not path:
        return _MISSING
    current = data
    for part in path.split("."):
        if isinstance(current, dict):
            if part not in current:
                return _MISSING
            current = current[part]
        elif isinstance(current, list) and part.isdigit() and int(part) < len(current):
            current = current[int(part)]
        else:
            return _MISSING
    return current


def merge_tokens(*layers: dict | None) -> dict:
    out = deepcopy(DEFAULT_TOKENS)
    for layer in layers:
        if not layer:
            continue
        for key, value in layer.items():
            if value is None:
                continue
            if isinstance(value, dict):
                out.setdefault(key, {}).update({k: v for k, v in value.items() if v})
            else:
                out[key] = value
    return out


def resolve_props(props_schema: dict, profile: dict, template_props: dict, bindings: dict, overrides: dict) -> dict:
    resolved: dict[str, Any] = {}
    for prop in props_schema.get("props", []):
        name = prop["name"]
        if name in overrides:
            resolved[name] = overrides[name]
            continue
        if name in template_props:
            resolved[name] = template_props[name]
            continue
        bound = get_path(profile, bindings.get(name) or prop.get("bind"))
        if bound is not _MISSING and bound not in (None, "", []):
            resolved[name] = bound
            continue
        if prop.get("default") is not None:
            resolved[name] = prop["default"]
    # Props passed by the template or the user that the schema doesn't list still flow through,
    # so hand-written components keep working.
    for source in (template_props, overrides):
        for key, value in source.items():
            resolved.setdefault(key, value)
    return resolved


def _is_footer(section: dict) -> bool:
    return section["id"] == "footer" or "footer" in str(section.get("component", ""))


def order_sections(sections: list[dict], order: list[str], hidden: list[str]) -> list[dict]:
    """The template's sections in the portfolio's order.

    `order` may be older than the template (after a template switch or upgrade). A section
    it doesn't mention goes right after its neighbour in the template, not at the end, and
    the template's footer always stays last. The builder mirrors this in orderedSections().
    """
    by_id = {s["id"]: s for s in sections}
    result = [by_id[i] for i in dict.fromkeys(order) if i in by_id]
    placed = {s["id"] for s in result}
    for index, section in enumerate(sections):
        if section["id"] in placed:
            continue
        before = next((sections[j]["id"] for j in range(index - 1, -1, -1) if sections[j]["id"] in placed), None)
        at = 0 if before is None else next(k for k, s in enumerate(result) if s["id"] == before) + 1
        result.insert(at, section)
        placed.add(section["id"])
    if sections and _is_footer(sections[-1]):
        result = [s for s in result if s["id"] != sections[-1]["id"]] + [sections[-1]]
    hidden_set = set(hidden)
    return [s for s in result if s["id"] not in hidden_set]


def build_seo(profile: dict, meta: dict) -> dict:
    basics = profile.get("basics") or {}
    name = basics.get("name") or meta.get("title") or "Portfolio"
    label = basics.get("label") or ""
    title = meta.get("title") or (f"{name} | {label}" if label else name)
    description = meta.get("description") or basics.get("summary") or f"Portfolio of {name}."
    description = " ".join(str(description).split())[:300]
    same_as = [p.get("url") for p in basics.get("profiles") or [] if isinstance(p, dict) and p.get("url")]
    jsonld = {"@context": "https://schema.org", "@type": "Person", "name": name}
    if label:
        jsonld["jobTitle"] = label
    if description:
        jsonld["description"] = description
    if meta.get("site_url") or basics.get("url"):
        jsonld["url"] = meta.get("site_url") or basics.get("url")
    if basics.get("image"):
        jsonld["image"] = basics["image"]
    if same_as:
        jsonld["sameAs"] = same_as
    return {
        "title": title[:70],
        "description": description,
        "site_url": (meta.get("site_url") or "").rstrip("/"),
        "image": meta.get("image") or basics.get("image") or "",
        "lang": meta.get("lang") or "en",
        "name": name,
        "jsonld": jsonld,
    }


def effective_sections(template_sections: list[dict], overrides: dict) -> list[dict]:
    """The template's sections with the portfolio's swaps and added sections applied.

    A swapped section keeps its id (anchor, order, visibility) but is drawn by another
    component; the template's props and bindings were written for the old one, so they
    are dropped and the new component binds to the profile through its own props schema.
    Added sections go before the template's footer, or at the end if it has none.
    """
    swaps = overrides.get("swaps") or {}
    out = []
    for s in template_sections:
        swap = swaps.get(s["id"])
        out.append({**s, "component": swap["component"], "version": swap["version"], "props": {}, "bindings": {}} if swap else s)
    taken = {s["id"] for s in out}
    added = [{"id": a["id"], "component": a["component"], "version": a["version"], "props": {}, "bindings": {}}
             for a in overrides.get("added") or [] if a["id"] not in taken]
    at = len(out) - 1 if out and _is_footer(out[-1]) else len(out)
    return out[:at] + added + out[at:]


def clean_profile(profile: dict) -> dict:
    """Drop entries that would render as empty UI: a link without a URL, a list row with nothing filled in."""
    def filled(item: Any) -> bool:
        if isinstance(item, dict):
            return any(filled(v) for v in item.values())
        if isinstance(item, list):
            return any(filled(v) for v in item)
        return item not in (None, "")

    out = {}
    for key, value in (profile or {}).items():
        if isinstance(value, list):
            value = [v for v in value if filled(v)]
        out[key] = value
    basics = dict(out.get("basics") or {})
    if isinstance(basics.get("profiles"), list):
        basics["profiles"] = [p for p in basics["profiles"] if isinstance(p, dict) and str(p.get("url") or "").strip()]
    if basics:
        out["basics"] = basics
    return out


def drop_dead_anchors(props: dict, visible: set[str]) -> dict:
    """Remove list items that link to a section on this page that isn't shown (a nav link to a hidden section)."""
    def keep(item: Any) -> bool:
        href = item.get("href") if isinstance(item, dict) else None
        return not (isinstance(href, str) and href.startswith("#") and len(href) > 1 and href[1:] not in visible)

    return {k: [v for v in val if keep(v)] if isinstance(val, list) else val for k, val in props.items()}


VersionLoader = Callable[[str, str], dict | None]
"""(component_slug, version) -> {"component": {...}, "version": {...}} or None"""


def build_manifest(
    *,
    portfolio: dict,
    template: dict,
    profile: dict,
    load_version: VersionLoader,
    target: str,
    release_number: int | None = None,
) -> dict:
    """Assemble the manifest.

    portfolio: {"name", "slug", "owner", "overrides"}
    template:  {"slug", "version", "sections", "tokens"}
    """
    overrides = portfolio.get("overrides") or {}
    profile = clean_profile(profile)
    sections_out = []
    sections = effective_sections(template["sections"], overrides)
    for section in order_sections(sections, overrides.get("order", []), overrides.get("hidden", [])):
        loaded = load_version(section["component"], section["version"])
        if loaded is None:
            raise ResolveError(f"component {section['component']}@{section['version']} was not found")
        comp, ver = loaded["component"], loaded["version"]
        props = resolve_props(
            ver.get("props_schema") or {},
            profile,
            section.get("props") or {},
            section.get("bindings") or {},
            (overrides.get("props") or {}).get(section["id"], {}),
        )
        sections_out.append(
            {
                "id": section["id"],
                "component": {
                    "slug": comp["slug"],
                    "name": comp["name"],
                    "version": ver["version"],
                    "author": comp["author"],
                    "license": comp.get("license", "MIT"),
                    "component_id": str(comp["id"]),
                    "version_id": str(ver["id"]),
                },
                "props": props,
                "implementations": ver["implementations"],
            }
        )
    meta = overrides.get("meta") or {}
    return {
        "schema": MANIFEST_SCHEMA,
        "generator": "devfolio",
        "generated_at": datetime.now(UTC).isoformat(),
        "target": target,
        "portfolio": {"name": portfolio["name"], "slug": portfolio["slug"], "owner": portfolio.get("owner", "")},
        "template": {"slug": template["slug"], "version": template["version"]},
        "release": {"number": release_number},
        "tokens": merge_tokens(template.get("tokens"), overrides.get("tokens")),
        # Script URLs are blanked here whatever their source: profile, template props or overrides.
        "seo": strip_unsafe(build_seo(profile, meta)),
        "sections": [{**s, "props": strip_unsafe(drop_dead_anchors(s["props"], {x["id"] for x in sections_out}))}
                     for s in sections_out],
    }


# Parts of a manifest that change on every build without changing the site.
_VOLATILE = ("generated_at", "release")


def content_fingerprint(manifest: dict) -> str:
    """A hash of what the published site contains: two manifests with the same fingerprint build the same site."""
    import hashlib
    import json

    stable = {k: v for k, v in manifest.items() if k not in _VOLATILE}
    return hashlib.sha256(json.dumps(stable, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()
