from tests.conftest import register


def test_register_sets_httponly_cookie_and_me_works(client):
    res = client.post("/api/auth/register", json={"email": "Ada@Example.com", "username": "Ada", "password": "correct-horse-battery"})
    assert res.status_code == 201
    cookie = res.headers["set-cookie"]
    assert "df_session=" in cookie and "HttpOnly" in cookie and "SameSite=lax" in cookie
    assert "password" not in res.text
    me = client.get("/api/auth/me").json()
    assert me["email"] == "ada@example.com" and me["username"] == "ada"


def test_duplicate_email_is_rejected(client):
    register(client)
    res = client.post("/api/auth/register", json={"email": "ada@example.com", "username": "other", "password": "correct-horse-battery"})
    assert res.status_code == 409


def test_login_wrong_password_gives_one_generic_message(client):
    register(client)
    client.cookies.clear()
    wrong = client.post("/api/auth/login", json={"email": "ada@example.com", "password": "nope-nope-nope"})
    unknown = client.post("/api/auth/login", json={"email": "who@example.com", "password": "nope-nope-nope"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_bearer_token_for_scripts(client):
    register(client)
    client.cookies.clear()
    token = client.post("/api/auth/token", json={"email": "ada@example.com", "password": "correct-horse-battery"}).json()
    res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token['access_token']}"})
    assert res.status_code == 200


def test_logout_clears_session(client):
    register(client)
    client.post("/api/auth/logout")
    assert client.get("/api/auth/me").status_code == 401


def test_login_is_rate_limited(client):
    codes = [client.post("/api/auth/login", json={"email": "x@example.com", "password": "nope-nope-nope"}).status_code for _ in range(12)]
    assert 429 in codes


def test_no_debug_endpoint_and_health_reveals_nothing(client):
    """v1 exposed parts of the database URI and JWT secret at /api/auth/debug-env."""
    assert client.get("/api/auth/debug-env").status_code in (404, 405)
    res = client.get("/api/health")
    assert res.json() == {"status": "ok"}
    for secret_hint in ("postgres", "JWT", "secret", "DATABASE"):
        assert secret_hint not in res.text


def test_cors_allows_only_configured_origins(client):
    ok = client.options("/api/health", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"})
    bad = client.options("/api/health", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert "access-control-allow-origin" not in bad.headers


def test_security_headers(client):
    res = client.get("/api/health")
    assert res.headers["x-content-type-options"] == "nosniff"
    assert res.headers["x-frame-options"] == "DENY"


def test_unhandled_errors_hide_details(client, monkeypatch):
    from devfolio_api.routers import leaderboard as lb

    def boom(*a, **k):
        raise RuntimeError("postgresql://user:hunter2@db/prod")

    monkeypatch.setattr(lb.leaderboard, "compute", boom)
    with __import__("fastapi.testclient").testclient.TestClient(client.app, raise_server_exceptions=False) as c:
        res = c.get("/api/leaderboard/components")
    assert res.status_code == 500
    assert "hunter2" not in res.text


def test_session_endpoint_never_401s(client):
    assert client.get("/api/auth/session").json() == {"user": None}
    register(client)
    assert client.get("/api/auth/session").json()["user"]["username"] == "ada"
