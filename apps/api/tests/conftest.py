"""Test setup.

Tests run against a real PostgreSQL database (JSONB, row locks and trigram
indexes are part of what we test). Point TEST_DATABASE_URL at an empty
database; every test starts from empty tables plus the official packages.

    createdb devfolio_test
    TEST_DATABASE_URL=postgresql+psycopg://postgres@localhost:5432/devfolio_test pytest
"""
import os

from cryptography.fernet import Fernet

TEST_DB = os.environ.get("TEST_DATABASE_URL", "postgresql+psycopg://postgres@localhost:5432/devfolio_test")
os.environ["DATABASE_URL"] = TEST_DB
os.environ.setdefault("JWT_SECRET", "test-secret-" + "x" * 40)
os.environ.setdefault("ENCRYPTION_KEY", Fernet.generate_key().decode())
os.environ.setdefault("CORS_ORIGINS", "http://localhost:5173")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from devfolio_api import models  # noqa: E402,F401
from devfolio_api.cli import seed  # noqa: E402
from devfolio_api.db import Base, reset_engine  # noqa: E402
from devfolio_api.main import create_app  # noqa: E402
from devfolio_api.ratelimit import auth_limiter, import_limiter, upload_limiter  # noqa: E402


@pytest.fixture(scope="session")
def engine():
    eng = reset_engine(TEST_DB)
    with eng.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm"))
    Base.metadata.drop_all(eng)
    Base.metadata.create_all(eng)
    yield eng
    eng.dispose()


@pytest.fixture(autouse=True)
def clean_db(engine):
    tables = ", ".join(t.name for t in reversed(Base.metadata.sorted_tables))
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    seed(demo=False)
    auth_limiter.reset()
    upload_limiter.reset()
    import_limiter.reset()
    yield


@pytest.fixture
def client():
    with TestClient(create_app()) as c:
        yield c


def register(client: TestClient, username: str = "ada", email: str | None = None) -> dict:
    res = client.post(
        "/api/auth/register",
        json={"email": email or f"{username}@example.com", "username": username, "password": "correct-horse-battery"},
    )
    assert res.status_code == 201, res.text
    return res.json()


@pytest.fixture
def user(client):
    return register(client)


@pytest.fixture
def other_client():
    """A second, separately signed-in browser."""
    with TestClient(create_app()) as c:
        register(c, "grace")
        yield c


SAMPLE_PROFILE = {
    "basics": {
        "name": "Ada Lovelace",
        "label": "Engineer",
        "email": "ada@example.com",
        "summary": "I build engines.",
        "profiles": [{"network": "GitHub", "url": "https://github.com/ada"}],
    },
    "projects": [{"name": "Orbit", "description": "Satellite tracker", "keywords": ["WebGL"]}],
    "work": [{"name": "Engines Ltd", "position": "Lead", "startDate": "2023-01"}],
    "skills": [{"name": "Frontend", "keywords": ["React", "Vue"]}],
}


def simple_component(slug: str = "hello-card", version: str = "1.0.0", **extra) -> dict:
    return {
        "slug": slug,
        "name": "Hello Card",
        "description": "Says hello",
        "tags": ["Card", "hello"],
        "version": {
            "version": version,
            "props_schema": {"props": [{"name": "name", "type": "string", "bind": "basics.name", "default": "You"}]},
            "implementations": {
                "react": {
                    "entry": "HelloCard.jsx",
                    "files": [
                        {"path": "HelloCard.jsx", "content": "export default function HelloCard({ name }) { return <p>Hello {name}</p>; }"}
                    ],
                }
            },
        },
        **extra,
    }
