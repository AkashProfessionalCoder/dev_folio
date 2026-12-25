"""Adding, swapping and removing sections, and rolling back to an older release (test report H3)."""
import json

from .conftest import simple_component
from .test_portfolios import make_portfolio


def content(client, pid):
    files = client.get(f"/api/portfolios/{pid}/preview").json()["files"]
    return json.loads(files["src/content.json"])["sections"]


def test_add_a_shared_component_before_the_footer(client, user):
    p = make_portfolio(client)
    client.post("/api/components", json=simple_component())
    res = client.patch(f"/api/portfolios/{p['id']}",
                       json={"overrides": {"added": [{"id": "hello", "component": "hello-card", "version": "1.0.0"}]}})
    assert res.status_code == 200, res.text
    sections = content(client, p["id"])
    ids = [s["id"] for s in sections]
    assert ids[-2:] == ["hello", "footer"]
    assert next(s for s in sections if s["id"] == "hello")["props"]["name"] == "Ada Lovelace"  # bound to the profile


def test_swap_a_template_section_for_another_component(client, user):
    p = make_portfolio(client)
    client.patch(f"/api/portfolios/{p['id']}",
                 json={"overrides": {"swaps": {"projects": {"component": "bento-projects", "version": "1.0.0"}}}})
    files = client.get(f"/api/portfolios/{p['id']}/preview").json()["files"]
    manifest = json.loads(files["devfolio.json"])
    projects = next(s for s in manifest["sections"] if s["id"] == "projects")
    assert projects["component"]["slug"] == "bento-projects"
    assert [s["id"] for s in manifest["sections"]].index("projects") == 3  # same place as before
    assert any("bento" in path.lower() for path in files)


def test_removing_an_added_section_and_hiding_a_template_one(client, user):
    p = make_portfolio(client)
    client.patch(f"/api/portfolios/{p['id']}", json={"overrides": {
        "added": [{"id": "stats", "component": "stats-counter", "version": "1.0.0"}], "hidden": ["skills"]}})
    assert "stats" in [s["id"] for s in content(client, p["id"])]
    client.patch(f"/api/portfolios/{p['id']}", json={"overrides": {"added": [], "hidden": ["skills"]}})
    ids = [s["id"] for s in content(client, p["id"])]
    assert "stats" not in ids and "skills" not in ids


def test_sections_cannot_use_someone_elses_private_component(client, user, other_client):
    other_client.post("/api/components", json=simple_component("secret-card", visibility="private"))
    p = make_portfolio(client)
    res = client.patch(f"/api/portfolios/{p['id']}",
                       json={"overrides": {"added": [{"id": "x", "component": "secret-card", "version": "1.0.0"}]}})
    assert res.status_code == 404
    res = client.patch(f"/api/portfolios/{p['id']}",
                       json={"overrides": {"swaps": {"hero": {"component": "aurora-hero", "version": "9.9.9"}}}})
    assert res.status_code == 422
    dup = [{"id": "a", "component": "stats-counter", "version": "1.0.0"}] * 2
    assert client.patch(f"/api/portfolios/{p['id']}", json={"overrides": {"added": dup}}).status_code == 422


def test_rollback_publishes_old_content_as_a_new_release(client, user):
    p = make_portfolio(client)
    v1 = client.post(f"/api/portfolios/{p['id']}/releases", json={"notes": "first"}).json()
    client.patch(f"/api/portfolios/{p['id']}", json={"overrides": {"props": {"hero": {"name": "Countess Ada"}}}})
    client.post(f"/api/portfolios/{p['id']}/releases", json={"notes": "second"})
    res = client.post(f"/api/portfolios/{p['id']}/releases/{v1['number']}/rollback")
    assert res.status_code == 201, res.text
    v3 = res.json()
    assert v3["number"] == 3 and v3["notes"] == "Rolled back to v1"
    import io
    import zipfile
    zf = zipfile.ZipFile(io.BytesIO(client.get(f"/api/portfolios/{p['id']}/releases/3/export").content))
    text = zf.read(next(n for n in zf.namelist() if n.endswith("src/content.json"))).decode()
    assert "Countess Ada" not in text and "Ada Lovelace" in text
    # The draft still has the newer edit.
    assert "Countess Ada" in json.dumps(content(client, p["id"]))
    assert client.post(f"/api/portfolios/{p['id']}/releases/99/rollback").status_code == 404


def test_publishing_with_no_changes_is_refused(client, user):
    """Reported by pavi: publishing again without changing anything created empty releases."""
    p = make_portfolio(client)
    status = client.get(f"/api/portfolios/{p['id']}/publish-status").json()
    assert status == {"latest_release": None, "changed": True}
    assert client.post(f"/api/portfolios/{p['id']}/releases", json={"notes": "first"}).status_code == 201
    assert client.get(f"/api/portfolios/{p['id']}/publish-status").json() == {"latest_release": 1, "changed": False}

    again = client.post(f"/api/portfolios/{p['id']}/releases", json={"notes": "same"})
    assert again.status_code == 409 and "Nothing has changed since v1" in again.json()["detail"]
    assert len(client.get(f"/api/portfolios/{p['id']}/releases").json()) == 1

    # Any real change (profile text, section edits, framework) makes the next publish go through.
    client.patch(f"/api/portfolios/{p['id']}", json={"overrides": {"props": {"hero": {"name": "Countess Ada"}}}})
    assert client.get(f"/api/portfolios/{p['id']}/publish-status").json()["changed"] is True
    assert client.post(f"/api/portfolios/{p['id']}/releases", json={"notes": "edit"}).status_code == 201
    client.patch(f"/api/portfolios/{p['id']}", json={"target": "vue-vite"})
    assert client.post(f"/api/portfolios/{p['id']}/releases", json={"notes": "vue"}).status_code == 201


def test_rolling_back_to_identical_content_is_refused(client, user):
    p = make_portfolio(client)
    client.post(f"/api/portfolios/{p['id']}/releases", json={"notes": "first"})
    assert client.post(f"/api/portfolios/{p['id']}/releases/1/rollback").status_code == 409
    client.patch(f"/api/portfolios/{p['id']}", json={"overrides": {"props": {"hero": {"name": "Countess Ada"}}}})
    client.post(f"/api/portfolios/{p['id']}/releases", json={"notes": "second"})
    assert client.post(f"/api/portfolios/{p['id']}/releases/1/rollback").status_code == 201
    assert client.post(f"/api/portfolios/{p['id']}/releases/1/rollback").status_code == 409  # v3 already equals v1
