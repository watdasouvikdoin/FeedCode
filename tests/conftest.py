"""Shared fixtures.

Tests run against in-memory SQLite by default. Set TEST_DATABASE_URL to run the same suite
against PostgreSQL (CI does this with a service container).
"""

import os
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.db.base import Base
from app.main import create_app

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "sqlite://")


def make_settings(**overrides) -> Settings:
    values = {
        "environment": "test",
        "database_url": TEST_DATABASE_URL,
        "jwt_secret_key": "test-secret-key-that-is-long-enough-123456",
        "bcrypt_rounds": 4,
        "llm_provider": "fake",
        "rate_limit_requests": 1000,
        "google_api_key": None,
        "github_token": None,
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


@pytest.fixture
def settings() -> Settings:
    return make_settings()


@pytest.fixture
def app(settings: Settings):
    application = create_app(settings)
    engine = application.state.engine
    Base.metadata.create_all(engine)
    yield application
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def client(app) -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


def register_and_login(client: TestClient, email: str, password: str = "correct-horse-1") -> dict:
    """Create a user and return Authorization headers for them."""
    assert (
        client.post(
            "/api/v1/auth/register", json={"email": email, "password": password}
        ).status_code
        == 201
    )
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def auth_headers(client) -> dict:
    return register_and_login(client, "alice@example.com")


@pytest.fixture
def other_headers(client) -> dict:
    return register_and_login(client, "bob@example.com")
