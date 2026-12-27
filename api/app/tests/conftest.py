import os

os.environ["DATABASE_URL"] = (
    "postgresql+psycopg://recipe:recipe@localhost:5432/recipes_test"
)
os.environ.setdefault("JWT_SECRET", "test-secret")

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from alembic import command
from app.config import settings
from app.database import engine
from app.main import app


@pytest.fixture(scope="session", autouse=True)
def apply_migrations():
    """Build the test database's tables once, from the real migrations."""
    assert settings.database_url.endswith("/recipes_test"), (
        "Refusing to run tests against a non-test database"
    )
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture(autouse=True)
def clean_tables():
    """Empty every table before each test, so tests never share data."""
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE users, recipes RESTART IDENTITY CASCADE"))


@pytest.fixture
def client():
    """A TestClient that sends requests to the app without starting a server."""
    with TestClient(app) as test_client:
        yield test_client


def _auth_headers(client, email):
    """Register a user with this email, log in, and return their auth headers."""
    user = {"email": email, "password": "testpass123", "display_name": "Test"}
    client.post("/auth/register", json=user)
    response = client.post(
        "/auth/login",
        data={"username": email, "password": user["password"]},
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def user_a_headers(client):
    """Headers for a logged-in user A."""
    return _auth_headers(client, "a@example.com")


@pytest.fixture
def user_b_headers(client):
    """Headers for a logged-in user B."""
    return _auth_headers(client, "b@example.com")


@pytest.fixture(autouse=True)
def media_dir(monkeypatch, tmp_path):
    """Send uploaded photos to a fresh temporary folder for each test."""
    monkeypatch.setattr(settings, "media_dir", tmp_path)
    return tmp_path
