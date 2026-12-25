import io
import json
import zipfile

import httpx
import pytest

from tests.conftest import SAMPLE_PROFILE, simple_component


def make_portfolio(client, template="aurora", target="react-vite", slug="me"):
    client.put("/api/profile", json={"data": SAMPLE_PROFILE})
    res = client.post("/api/portfolios", json={"name": "Me", "slug": slug, "template": template, "target": target})
    assert res.status_code == 201, res.text
    return res.json()


def test_profile_round_trip(client, user):
    assert client.get("/api/profile").json()["data"]["basics"]["name"] == "ada"
    client.put("/api/profile", json={"data": SAMPLE_PROFILE})
    assert client.get("/api/profile").json()["data"]["projects"][0]["name"] == "Orbit"


def test_templates_are_seeded(client):
    slugs = {t["slug"] for t in client.get("/api/templates").json()}
    assert {"aurora", "paper", "sunset"} <= slugs


def test_template_must_reference_existing_component_versions(client, user):
    bad = {"slug": "mine", "name": "Mine", "version": {"version": "1.0.0", "sections": [
        {"id": "hero", "component": "aurora-hero", "version": "9.9.9"}]}}
    res = client.post("/api/templates", json=bad)
    assert res.status_code == 422 and "aurora-hero@9.9.9" in res.json()["detail"]


def test_tokens_reject_css_injection(client, user):
    bad = {"slug": "evil", "name": "Evil", "version": {"version": "1.0.0", "sections": [
        {"id": "hero", "component": "aurora-hero", "version": "1.0.0"}],
        "tokens": {"colors": {"bg": "red; } body { display:none"}}}}
    assert client.post("/api/templates", json=bad).status_code == 422


def test_preview_fills_sections_from_profile(client, user):
    p = make_portfolio(client)
    preview = client.get(f"/api/portfolios/{p['id']}/preview").json()
    content = json.loads(preview["files"]["src/content.json"])
    hero = next(s for s in content["sections"] if s["id"] == "hero")
    assert hero["props"]["name"] == "Ada Lovelace"
    projects = next(s for s in content["sections"] if s["id"] == "projects")
    assert projects["props"]["projects"][0]["name"] == "Orbit"
    assert "react" in preview["dependencies"]


def test_overrides_reorder_hide_and_edit(client, user):
    p = make_portfolio(client)
    patch = {"overrides": {"order": ["nav", "projects", "hero", "about", "experience", "skills", "contact", "footer"], "hidden": ["skills"],
                           "props": {"hero": {"name": "Countess Ada"}}, "tokens": {"colors": {"accent": "#ff0000"}}}}
    assert client.patch(f"/api/portfolios/{p['id']}", json=patch).status_code == 200
    files = client.get(f"/api/portfolios/{p['id']}/preview").json()["files"]
    ids = [s["id"] for s in json.loads(files["src/content.json"])["sections"]]
    assert ids[:3] == ["nav", "projects", "hero"] and "skills" not in ids
    assert json.loads(files["src/content.json"])["sections"][2]["props"]["name"] == "Countess Ada"
    assert "--df-color-accent: #ff0000;" in files["src/styles/theme.css"]


def test_switching_template_keeps_profile_data(client, user):
    p = make_portfolio(client)
    client.patch(f"/api/portfolios/{p['id']}", json={"template": "paper"})
    files = client.get(f"/api/portfolios/{p['id']}/preview").json()["files"]
    hero = next(s for s in json.loads(files["src/content.json"])["sections"] if s["id"] == "hero")
    assert hero["props"]["name"] == "Ada Lovelace"
    assert "Fraunces" in files["src/styles/theme.css"]


@pytest.mark.parametrize("target,expect", [
    ("react-vite", ["src/App.jsx", "vite.config.js", "index.html"]),
    ("nextjs", ["app/page.jsx", "app/layout.jsx", "next.config.mjs"]),
    ("vue-vite", ["src/App.vue", "src/main.js"]),
])
def test_every_target_generates_a_complete_project(client, user, target, expect):
    p = make_portfolio(client, target=target)
    files = client.get(f"/api/portfolios/{p['id']}/preview").json()["files"]
    for path in [*expect, "package.json", ".github/workflows/deploy.yml", "README.md", "CREDITS.md", "devfolio.json",
                 "public/robots.txt", "public/favicon.svg"]:
        assert path in files, f"{target} is missing {path}"
    assert "actions/deploy-pages@v4" in files[".github/workflows/deploy.yml"]


def test_vue_target_needs_vue_implementations(client, user):
    client.post("/api/components", json=simple_component())
    client.post("/api/templates", json={"slug": "react-only", "name": "R", "version": {"version": "1.0.0", "sections": [
        {"id": "hello", "component": "hello-card", "version": "1.0.0"}]}})
    p = make_portfolio(client, template="react-only", target="vue-vite")
    res = client.get(f"/api/portfolios/{p['id']}/preview")
    assert res.status_code == 422 and "hello (hello-card@1.0.0)" in res.json()["detail"]


def test_publish_creates_numbered_immutable_releases(client, user):
    p = make_portfolio(client)
    r1 = client.post(f"/api/portfolios/{p['id']}/releases", json={"notes": "first"}).json()
    client.put("/api/profile", json={"data": {**SAMPLE_PROFILE, "basics": {**SAMPLE_PROFILE["basics"], "name": "Changed"}}})
    r2 = client.post(f"/api/portfolios/{p['id']}/releases", json={"notes": "second"}).json()
    assert (r1["number"], r2["number"]) == (1, 2)
    assert r1["deploy_status"] == "none"
    assert {c["slug"] for c in r1["components"]} >= {"aurora-hero", "project-grid"}

    z1 = zipfile.ZipFile(io.BytesIO(client.get(f"/api/portfolios/{p['id']}/releases/1/export").content))
    content = json.loads(z1.read("me-v1-react-vite/src/content.json"))
    assert next(s for s in content["sections"] if s["id"] == "hero")["props"]["name"] == "Ada Lovelace"
    listed = client.get(f"/api/portfolios/{p['id']}/releases").json()
    assert [r["number"] for r in listed] == [2, 1]


def test_old_release_exports_to_another_framework(client, user):
    p = make_portfolio(client)
    client.post(f"/api/portfolios/{p['id']}/releases", json={})
    res = client.get(f"/api/portfolios/{p['id']}/releases/1/export?target=nextjs")
    names = zipfile.ZipFile(io.BytesIO(res.content)).namelist()
    assert "me-v1-nextjs/app/page.jsx" in names


def test_export_zip_is_deterministic(client, user):
    p = make_portfolio(client)
    client.post(f"/api/portfolios/{p['id']}/releases", json={})
    a = client.get(f"/api/portfolios/{p['id']}/releases/1/export").content
    b = client.get(f"/api/portfolios/{p['id']}/releases/1/export").content
    assert a == b


def test_portfolios_are_private_to_their_owner(client, user, other_client):
    p = make_portfolio(client)
    assert other_client.get(f"/api/portfolios/{p['id']}").status_code == 404
    assert other_client.post(f"/api/portfolios/{p['id']}/releases", json={}).status_code == 404


def test_deploy_token_is_encrypted_and_never_returned(client, user, engine):
    from sqlalchemy import text

    p = make_portfolio(client)
    token = "github_pat_" + "a" * 40
    res = client.put(f"/api/portfolios/{p['id']}/deploy-target",
                     json={"repo_owner": "ada", "repo_name": "ada.github.io", "token": token})
    assert res.status_code == 200 and token not in res.text
    assert res.json()["deploy_target"]["repo_name"] == "ada.github.io"
    with engine.connect() as conn:
        stored = conn.execute(text("select token_encrypted from deploy_targets")).scalar()
    assert token not in stored
    files = client.get(f"/api/portfolios/{p['id']}/preview").json()["files"]
    assert "https://ada.github.io/" in files["index.html"]  # canonical URL follows the repo
    assert "Sitemap: https://ada.github.io/sitemap.xml" in files["public/robots.txt"]


class FakeGitHub:
    """Just enough of the Git Data API for a publish."""

    def __init__(self):
        self.calls = []
        self.tree = None
        self.blobs = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        path, method = request.url.path, request.method
        self.calls.append((method, path))
        if method == "GET" and path.endswith("/git/ref/heads/main"):
            return httpx.Response(200, json={"object": {"sha": "parent-sha"}})
        if method == "GET" and "/git/commits/" in path:
            return httpx.Response(200, json={"tree": {"sha": "base-tree"}})
        if method == "GET" and "/git/trees/" in path:
            return httpx.Response(200, json={"tree": [
                {"path": "CNAME", "mode": "100644", "type": "blob", "sha": "cname-sha"},
                {"path": "old.txt", "mode": "100644", "type": "blob", "sha": "old-sha"}]})
        if method == "POST" and path.endswith("/git/blobs"):
            body = json.loads(request.content)
            assert body["encoding"] == "base64"
            self.blobs.append(body["content"])
            return httpx.Response(201, json={"sha": f"blob-{len(self.blobs)}"})
        if method == "POST" and path.endswith("/git/trees"):
            self.tree = json.loads(request.content)["tree"]
            return httpx.Response(201, json={"sha": "new-tree"})
        if method == "POST" and path.endswith("/git/commits"):
            body = json.loads(request.content)
            assert body["parents"] == ["parent-sha"] and body["tree"] == "new-tree"
            return httpx.Response(201, json={"sha": "commit-sha"})
        if method == "PATCH" and path.endswith("/git/refs/heads/main"):
            return httpx.Response(200, json={})
        if method == "POST" and path.endswith("/pages"):
            return httpx.Response(201, json={})
        return httpx.Response(404, json={"message": "Not Found"})


def test_publish_pushes_a_commit_to_github(client, user, monkeypatch):
    fake = FakeGitHub()
    from devfolio_api.services import github_publish

    real_init = github_publish.GitHubPublisher.__init__
    monkeypatch.setattr(github_publish.GitHubPublisher, "__init__",
                        lambda self, token, api_url="", transport=None: real_init(self, token, api_url="https://api.github.com",
                                                                                  transport=httpx.MockTransport(fake)))
    p = make_portfolio(client)
    client.put(f"/api/portfolios/{p['id']}/deploy-target",
               json={"repo_owner": "ada", "repo_name": "portfolio", "token": "github_pat_" + "a" * 40})
    release = client.post(f"/api/portfolios/{p['id']}/releases", json={"notes": "hello"}).json()
    assert release["deploy_status"] == "pushed" and release["deploy_commit_sha"] == "commit-sha"
    paths = {e["path"] for e in fake.tree}
    assert "CNAME" in paths and "old.txt" not in paths  # user's custom domain kept, stale files dropped
    assert ".github/workflows/deploy.yml" in paths and "src/App.jsx" in paths


def test_publish_failure_is_recorded_not_raised(client, user, monkeypatch):
    from devfolio_api.services import github_publish

    real_init = github_publish.GitHubPublisher.__init__
    monkeypatch.setattr(github_publish.GitHubPublisher, "__init__",
                        lambda self, token, api_url="", transport=None: real_init(
                            self, token, transport=httpx.MockTransport(lambda r: httpx.Response(401, json={"message": "Bad credentials"}))))
    p = make_portfolio(client)
    client.put(f"/api/portfolios/{p['id']}/deploy-target",
               json={"repo_owner": "ada", "repo_name": "portfolio", "token": "github_pat_" + "a" * 40})
    release = client.post(f"/api/portfolios/{p['id']}/releases", json={}).json()
    assert release["deploy_status"] == "failed"
    assert "invalid or expired" in release["deploy_error"]
    assert "github_pat_" not in release["deploy_error"]


def test_leaderboard_counts_real_use_and_ignores_self_use(client, user, other_client):
    client.post("/api/components", json=simple_component())
    client.post("/api/templates", json={"slug": "hello-tpl", "name": "H", "version": {"version": "1.0.0", "sections": [
        {"id": "hello", "component": "hello-card", "version": "1.0.0"}]}})
    # The author publishing with their own component doesn't count.
    mine = make_portfolio(client, template="hello-tpl")
    client.post(f"/api/portfolios/{mine['id']}/releases", json={})
    board = client.get("/api/leaderboard/components?period=week").json()
    assert "hello-card" not in {e["slug"] for e in board["entries"]}
    # Someone else using it, starring it and forking it does.
    theirs = make_portfolio(other_client, template="hello-tpl", slug="grace")
    other_client.post(f"/api/portfolios/{theirs['id']}/releases", json={})
    other_client.post(f"/api/portfolios/{theirs['id']}/releases", json={})  # same user twice counts once
    other_client.put("/api/components/hello-card/star")
    other_client.post("/api/components/hello-card/fork", json={"slug": "hello-fork"})
    board = client.get("/api/leaderboard/components?period=week")
    assert board.headers["cache-control"] == "public, max-age=120"
    entry = next(e for e in board.json()["entries"] if e["slug"] == "hello-card")
    assert (entry["uses"], entry["stars"], entry["forks"], entry["score"]) == (1, 1, 1, 3 + 1 + 2)
    assert entry["rank"] == 1


def test_template_composer_preview_and_save(client, user):
    body = {"sections": [{"id": "hero", "component": "aurora-hero", "version": "1.0.0", "props": {"ctaLabel": "Hi"}},
                         {"id": "work", "component": "project-grid", "version": "1.0.0"}],
            "tokens": {"colors": {"accent": "#ff00aa"}, "motion": "none"}}
    files = client.post("/api/templates/preview", json=body).json()["files"]
    assert "--df-color-accent: #ff00aa;" in files["src/styles/theme.css"]
    assert 'data-motion="none"' in files["index.html"]
    saved = client.post("/api/templates", json={"slug": "my-theme", "name": "My theme", "version": {"version": "1.0.0", **body}})
    assert saved.status_code == 201 and saved.json()["status"] == "community"
    bad = {**body, "sections": [{"id": "x", "component": "nope", "version": "1.0.0"}]}
    assert client.post("/api/templates/preview", json=bad).status_code == 422


def test_profile_refuses_script_links_and_exports_never_contain_them(client, user, engine):
    bad = json.loads(json.dumps(SAMPLE_PROFILE))
    bad["basics"]["profiles"] = [{"network": "X", "url": "javascript:alert(1)"}]
    res = client.put("/api/profile", json={"data": bad})
    assert res.status_code == 422 and "basics.profiles[0].url" in res.text

    # A bad link already in the database (written before this check) is still blanked in every target.
    p = make_portfolio(client)
    from sqlalchemy import text
    with engine.begin() as conn:
        conn.execute(text("UPDATE profiles SET data = CAST(:d AS jsonb)"), {"d": json.dumps(bad)})
    for target in ("react-vite", "vue-vite", "nextjs"):
        files = client.get(f"/api/portfolios/{p['id']}/preview?target={target}").json()["files"]
        assert "javascript:" not in "".join(v for k, v in files.items() if k.endswith(".json") or k.endswith(".html"))


def test_profile_refuses_impossible_dates(client, user):
    bad = json.loads(json.dumps(SAMPLE_PROFILE))
    bad.setdefault("work", [{}])[0]["startDate"] = "2024/13"
    res = client.put("/api/profile", json={"data": bad})
    assert res.status_code == 422 and "work[0].startDate" in res.text


def test_portfolio_names_are_trimmed_and_required(client, user):
    client.put("/api/profile", json={"data": SAMPLE_PROFILE})
    res = client.post("/api/portfolios", json={"name": "   ", "slug": "blank", "template": "aurora"})
    assert res.status_code == 422 and "enter a name" in res.text
    p = client.post("/api/portfolios", json={"name": "  My   site ", "slug": "mine", "template": "aurora"}).json()
    assert p["name"] == "My site"
    assert client.patch(f"/api/portfolios/{p['id']}", json={"name": " "}).status_code == 422


def test_new_profile_does_not_publish_the_sign_in_email(client, user):
    basics = client.get("/api/profile").json()["data"]["basics"]
    assert "email" not in basics


def test_hiding_a_section_removes_its_nav_link(client, user):
    p = make_portfolio(client)
    client.patch(f"/api/portfolios/{p['id']}", json={"overrides": {"hidden": ["about"]}})
    files = client.get(f"/api/portfolios/{p['id']}/preview").json()["files"]
    nav = next(s for s in json.loads(files["src/content.json"])["sections"] if s["id"] == "nav")
    assert "#about" not in json.dumps(nav) and "#projects" in json.dumps(nav)
