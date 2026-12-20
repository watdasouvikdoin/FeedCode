from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import make_settings


def _client(origins: str) -> TestClient:
    return TestClient(create_app(make_settings(cors_origins=origins)))


def test_allowed_origin_gets_cors_headers():
    client = _client("https://feedcode.example, http://localhost:5173/")
    response = client.options(
        "/api/v1/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_unknown_origin_gets_no_cors_headers():
    client = _client("https://feedcode.example")
    response = client.get("/api/v1/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in response.headers


def test_empty_origin_list_disables_cors():
    assert make_settings(cors_origins=" , ").cors_origin_list == []
