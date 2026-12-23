"""GitHub profile import: merges without overwriting, picks good repos, explains failures."""
import httpx
import pytest

from devfolio_api.services import github_import

USER = {"login": "ada", "name": "Ada Lovelace", "bio": "Engineer", "avatar_url": "https://avatars.example/ada.png",
        "blog": "ada.dev", "location": "London", "html_url": "https://github.com/ada"}


def repo(name, stars=0, **extra):
    return {"name": name, "owner": {"login": "ada"}, "html_url": f"https://github.com/ada/{name}", "description": f"{name} desc",
            "stargazers_count": stars, "pushed_at": "2026-12-01T00:00:00Z", "language": "Python", "topics": [], **extra}


REPOS = [
    repo("orbit", 50, topics=["space", "sim"], homepage="https://orbit.dev"),
    repo("engine", 120, language="Rust"),
    repo("forked-thing", 999, fork=True),
    repo("old", 80, archived=True),
    repo("ada"),                      # profile README repository
    repo("ada.github.io", 10),        # their own site
    repo("notes", 1, language=None),
]


def fake_github(user=USER, repos=REPOS, status=200):
    def handler(request: httpx.Request) -> httpx.Response:
        if status != 200:
            return httpx.Response(status, json={"message": "nope"})
        if request.url.path == "/users/ada":
            return httpx.Response(200, json=user)
        if request.url.path == "/users/ada/repos":
            assert request.url.params["type"] == "owner"
            return httpx.Response(200, json=repos)
        return httpx.Response(404, json={})
    return httpx.MockTransport(handler)


@pytest.fixture
def mock_github(monkeypatch):
    def install(**kw):
        real = github_import.fetch
        monkeypatch.setattr(github_import, "fetch", lambda username, api_url="", transport=None:
                            real(username, api_url="https://api.github.com", transport=fake_github(**kw)))
    return install


def test_merge_fills_only_empty_fields_and_picks_original_repos():
    profile = {"basics": {"name": "Countess Ada", "profiles": []}, "projects": [{"name": "Mine", "url": "https://github.com/ada/notes"}]}
    merged, summary = github_import.merge(profile, USER, REPOS, max_projects=6)
    assert merged["basics"]["name"] == "Countess Ada"  # never overwritten
    assert merged["basics"]["label"] == "Engineer" and merged["basics"]["url"] == "https://ada.dev"
    assert merged["basics"]["location"]["city"] == "London"
    assert merged["basics"]["profiles"] == [{"network": "GitHub", "username": "ada", "url": "https://github.com/ada"}]
    names = [p["name"] for p in merged["projects"]]
    assert names == ["Mine", "engine", "orbit"]  # by stars; forks, archived, README, site and duplicates skipped
    orbit = merged["projects"][2]
    assert orbit["url"] == "https://orbit.dev" and orbit["repository"] == "https://github.com/ada/orbit"
    assert orbit["keywords"] == ["Python", "space", "sim"]
    assert merged["skills"] == [{"name": "Languages", "keywords": ["Python", "Rust"]}]
    assert "name" not in summary.filled and summary.projects_added == ["engine", "orbit"]
    assert profile["projects"] == [{"name": "Mine", "url": "https://github.com/ada/notes"}]  # input untouched


def test_existing_skills_are_kept():
    merged, summary = github_import.merge({"skills": [{"name": "Mine", "keywords": ["Go"]}]}, USER, REPOS)
    assert merged["skills"] == [{"name": "Mine", "keywords": ["Go"]}] and summary.skills_added == []


def test_endpoint_returns_merged_profile_without_saving(client, user, mock_github):
    mock_github()
    client.put("/api/profile", json={"data": {"basics": {"name": "Ada"}}})
    res = client.post("/api/profile/import/github", json={"username": "@ada", "max_projects": 1})
    assert res.status_code == 200, res.text
    body = res.json()
    assert [p["name"] for p in body["data"]["projects"]] == ["engine"] and body["projects_added"] == ["engine"]
    assert "projects" not in client.get("/api/profile").json()["data"]  # nothing saved yet


@pytest.mark.parametrize("status,expected", [(404, 404), (403, 429), (500, 502)])
def test_endpoint_explains_github_errors(client, user, mock_github, status, expected):
    mock_github(status=status)
    res = client.post("/api/profile/import/github", json={"username": "ada"})
    assert res.status_code == expected and res.json()["detail"]


def test_bad_username_is_refused_before_calling_github(client, user):
    assert client.post("/api/profile/import/github", json={"username": "../../etc"}).status_code == 422


def test_import_needs_sign_in(client):
    assert client.post("/api/profile/import/github", json={"username": "ada"}).status_code == 401
