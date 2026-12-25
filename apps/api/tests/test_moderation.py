"""Reports, automatic hiding and the maintainer queue."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from devfolio_api.config import get_settings
from devfolio_api.main import create_app
from devfolio_api.routers.moderation import report_limiter

from .conftest import register, simple_component


@pytest.fixture(autouse=True)
def _reset_limiter():
    report_limiter.reset()


def make_admin(engine, username: str) -> None:
    with engine.begin() as conn:
        conn.execute(text("UPDATE users SET role = 'admin' WHERE username = :u"), {"u": username})


def reporters(n: int):
    for i in range(n):
        c = TestClient(create_app())
        register(c, f"reporter{i}")
        yield c


def test_report_and_report_again_updates_it(client, user, other_client):
    assert client.post("/api/components", json=simple_component()).status_code == 201
    first = other_client.post("/api/components/hello-card/reports", json={"reason": "broken", "details": "blank"})
    assert first.status_code == 201 and first.json()["status"] == "open"
    again = other_client.post("/api/components/hello-card/reports", json={"reason": "spam"})
    assert again.json()["id"] == first.json()["id"] and again.json()["reason"] == "spam"


def test_authors_cannot_report_themselves_and_reasons_are_checked(client, user, other_client):
    client.post("/api/components", json=simple_component())
    assert client.post("/api/components/hello-card/reports", json={"reason": "spam"}).status_code == 422
    assert other_client.post("/api/components/hello-card/reports", json={"reason": "meh"}).status_code == 422
    assert TestClient(create_app()).post("/api/components/hello-card/reports", json={"reason": "spam"}).status_code == 401


def test_enough_reports_hide_a_community_component_but_not_an_official_one(client, user, monkeypatch):
    monkeypatch.setattr(get_settings(), "auto_flag_reports", 2)
    client.post("/api/components", json=simple_component())
    people = list(reporters(2))
    people[0].post("/api/components/hello-card/reports", json={"reason": "malicious"})
    assert any(c["slug"] == "hello-card" for c in client.get("/api/components").json()["items"])
    people[1].post("/api/components/hello-card/reports", json={"reason": "malicious"})
    assert not any(c["slug"] == "hello-card" for c in client.get("/api/components").json()["items"])
    assert client.get("/api/components/hello-card").status_code == 200  # still reachable, pinned uses keep working

    # Official components are reviewed already; reports queue them for a look but don't hide them.
    for p in people:
        p.post("/api/components/aurora-hero/reports", json={"reason": "broken"})
    assert client.get("/api/components/aurora-hero").json()["status"] == "official"


def test_queue_is_for_maintainers_and_resolving_can_restore(client, user, other_client, engine, monkeypatch):
    monkeypatch.setattr(get_settings(), "auto_flag_reports", 1)
    client.post("/api/components", json=simple_component())
    rep = other_client.post("/api/components/hello-card/reports", json={"reason": "spam", "details": "ads"}).json()
    assert client.get("/api/moderation/queue").status_code == 403

    make_admin(engine, "ada")
    queue = client.get("/api/moderation/queue").json()
    item = queue["reported"][0]
    assert item["slug"] == "hello-card" and item["status"] == "flagged"
    assert item["open_reports"][0]["reporter"] == "grace" and item["open_reports"][0]["details"] == "ads"

    res = client.post(f"/api/moderation/reports/{rep['id']}/resolve",
                      json={"action": "dismiss", "note": "not spam", "component_status": "community"})
    assert res.status_code == 204
    assert client.get("/api/moderation/queue").json()["reported"] == []
    assert client.get("/api/components/hello-card").json()["status"] == "community"
    assert other_client.post(f"/api/moderation/reports/{rep['id']}/resolve", json={"action": "resolve"}).status_code == 403
