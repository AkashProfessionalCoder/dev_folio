"""Unit tests for pure functions: no database or HTTP."""
import pytest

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
    assert [s["id"] for s in order_sections(sections, ["c", "zzz", "a", "b"], ["b"])] == ["c", "a"]
    # Unlisted sections go next to their template neighbour, not at the end.
    assert [s["id"] for s in order_sections(sections, ["c", "a"], [])] == ["c", "a", "b"]


def test_template_switch_keeps_new_sections_in_place_and_footer_last():
    """Report H2: switching Aurora -> Terminal put stats and education after the footer."""
    aurora_order = ["nav", "hero", "about", "projects", "experience", "skills", "contact", "footer"]
    terminal = [{"id": i, "component": f"{i}-x"} for i in
                ["nav", "hero", "stats", "about", "projects", "experience", "skills", "education", "contact", "footer"]]
    ids = [s["id"] for s in order_sections(terminal, aurora_order, [])]
    assert ids == ["nav", "hero", "stats", "about", "projects", "experience", "skills", "education", "contact", "footer"]
    # Even if someone had moved the footer up, the template's footer stays last.
    moved = ["footer", "nav", "hero"]
    assert [s["id"] for s in order_sections(terminal, moved, [])][-1] == "footer"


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


@pytest.mark.parametrize("value", ["javascript:alert(1)", " JavaScript:alert(1)", "java\tscript:alert(1)", "vbscript:x",
                                   "data:text/html,<script>alert(1)</script>", "blob:https://x/1"])
def test_script_urls_are_detected(value):
    from devfolio_api.services.urls import is_allowed_link, is_script_url, strip_unsafe
    assert is_script_url(value) and not is_allowed_link(value)
    assert strip_unsafe({"a": [{"url": value}], "b": "fine"}) == {"a": [{"url": ""}], "b": "fine"}


@pytest.mark.parametrize("value", ["https://ada.dev", "http://x.y", "mailto:ada@example.com", "tel:+441234",
                                   "asset://3f0c2a4e-1b2c-4d5e-8f90-123456789abc", ""])
def test_normal_links_are_allowed(value):
    from devfolio_api.services.urls import is_allowed_link
    assert is_allowed_link(value)


def test_unsafe_links_lists_paths():
    from devfolio_api.services.urls import unsafe_links
    profile = {"basics": {"url": "ftp://x", "profiles": [{"url": "javascript:alert(1)"}]}, "projects": [{"url": "https://ok"}],
               "work": [{"summary": "javascript: is a language"}]}
    assert unsafe_links(profile) == ["basics.url", "basics.profiles[0].url"]


def test_bad_dates_are_found():
    from devfolio_api.services.urls import bad_dates
    profile = {"work": [{"startDate": "2024/13"}, {"startDate": "2024-13"}, {"startDate": "2024-03", "endDate": ""},
                        {"startDate": "2023-02-29"}, {"startDate": "2024-02-29"}, {"startDate": "2020"}]}
    assert bad_dates(profile) == ["work[0].startDate", "work[1].startDate", "work[3].startDate"]


def test_clean_profile_drops_empty_links_and_rows():
    from devfolio_api.services.resolver import clean_profile
    profile = {"basics": {"name": "Ada", "profiles": [{"network": "GitHub", "url": ""}, {"network": "X", "url": "https://x.com/a"}]},
               "work": [{}, {"name": "", "highlights": []}, {"name": "Analytical Engines"}]}
    out = clean_profile(profile)
    assert out["basics"]["profiles"] == [{"network": "X", "url": "https://x.com/a"}]
    assert out["work"] == [{"name": "Analytical Engines"}]


def test_nav_links_to_hidden_sections_are_dropped():
    from devfolio_api.services.resolver import drop_dead_anchors
    props = {"links": [{"label": "About", "href": "#about"}, {"label": "Work", "href": "#projects"},
                       {"label": "Blog", "href": "https://blog.example"}, {"label": "Top", "href": "#"}]}
    out = drop_dead_anchors(props, {"projects"})
    assert [link["label"] for link in out["links"]] == ["Work", "Blog", "Top"]
