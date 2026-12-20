from sqlalchemy.exc import OperationalError


def test_health_ok(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_health_reports_database_down(client, app, monkeypatch):
    def broken_factory():
        class Broken:
            def execute(self, *_):
                raise OperationalError("SELECT 1", {}, Exception("down"))

            def close(self):
                pass

        return Broken()

    monkeypatch.setattr(app.state, "session_factory", broken_factory)
    response = client.get("/api/v1/health")
    assert response.status_code == 503
    assert response.json()["database"] == "unavailable"


def test_root_redirects_to_docs(client):
    response = client.get("/", follow_redirects=False)
    assert response.status_code in (302, 307)
    assert response.headers["location"] == "/docs"


def test_unknown_route_uses_error_body(client):
    response = client.get("/api/v1/nope")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"
