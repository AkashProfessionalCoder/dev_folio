"""Unit tests for pure functions: no database or HTTP."""
from devfolio_api.services.codegen.common import pages_workflow, pascal
from devfolio_api.services.resolver import build_seo, get_path, merge_tokens, order_sections, resolve_props
from devfolio_api.services.scanning import scan_files


def test_get_path_handles_nesting_lists_and_missing():
    data = {"basics": {"location": {"city": "London"}}, "projects": [{"name": "A"}]}
    assert get_path(data, "basics.location.city") == "London"
    assert get_path(data, "projects.0.name") == "A"
    from devfolio_api.services.resolver import _MISSING
    assert get_path(data, "projects.5.name") is _MISSING


def test_resolve_props_priority():
    schema = {"props": [{"name": "name", "bind": "basics.name", "default": "You"}, {"name": "cta", "default": "Hi"}]}
    profile = {"basics": {"name": "Ada"}}
    assert resolve_props(schema, profile, {}, {}, {}) == {"name": "Ada", "cta": "Hi"}
    assert resolve_props(schema, profile, {"name": "Tpl"}, {}, {})["name"] == "Tpl"
    assert resolve_props(schema, profile, {"name": "Tpl"}, {}, {"name": "Mine"})["name"] == "Mine"
    assert resolve_props(schema, {}, {}, {}, {})["name"] == "You"
    assert resolve_props(schema, {"x": "Bound"}, {}, {"name": "x"}, {})["name"] == "Bound"


def test_order_sections():
    sections = [{"id": "a"}, {"id": "b"}, {"id": "c"}]
    assert [s["id"] for s in order_sections(sections, ["c", "zzz"], ["b"])] == ["c", "a"]


def test_merge_tokens_keeps_defaults():
    tokens = merge_tokens({"colors": {"accent": "#111"}}, {"radius": "4px", "motion": None})
    assert tokens["colors"]["accent"] == "#111" and tokens["colors"]["bg"]
    assert tokens["radius"] == "4px" and tokens["motion"] == "full"


def test_seo_escapes_and_builds_jsonld():
    seo = build_seo({"basics": {"name": "A <b>", "label": "Dev", "profiles": [{"url": "https://x.dev"}]}}, {})
    assert seo["title"] == "A <b> | Dev"
    assert seo["jsonld"]["sameAs"] == ["https://x.dev"]


def test_scan_ignores_font_hosts():
    files = [{"path": "a.css", "content": "@import 'https://fonts.googleapis.com/css2?family=Inter';"}]
    assert scan_files(files) == []


def test_pascal_names():
    assert pascal("aurora-hero") == "AuroraHero"
    assert pascal("3d-card") == "C3dCard"


def test_workflow_targets_the_right_folder():
    assert "path: out" in pages_workflow("nextjs")
    assert "path: dist" in pages_workflow("vue-vite")
    assert "${{ github.event.repository.name }}" in pages_workflow("react-vite")


def test_scan_ignores_a_vue_components_own_script_block():
    sfc = '<script setup>\nconst props = defineProps({ name: String })\n</script>\n\n<template><p>{{ name }}</p></template>\n'
    assert scan_files([{"path": "Hello.vue", "content": sfc}]) == []
    injected = '<template><div v-once>{{ x }}</div></template>\n<script setup>\nconst s = "<script src=x>"\n</script>\n'
    assert [f["code"] for f in scan_files([{"path": "Bad.vue", "content": injected}])] == ["script-tag"]
