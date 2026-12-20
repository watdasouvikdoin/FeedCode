API = "/api/v1/projects"


def create(client, headers, name="api"):
    return client.post(API, json={"name": name}, headers=headers)


def test_create_list_get_delete(client, auth_headers):
    created = create(client, auth_headers, "  backend  ")
    assert created.status_code == 201
    project = created.json()
    assert project["name"] == "backend"

    listed = client.get(API, headers=auth_headers).json()
    assert [p["id"] for p in listed] == [project["id"]]

    assert client.get(f"{API}/{project['id']}", headers=auth_headers).json()["name"] == "backend"
    assert client.delete(f"{API}/{project['id']}", headers=auth_headers).status_code == 204
    assert client.get(f"{API}/{project['id']}", headers=auth_headers).status_code == 404


def test_duplicate_name_conflicts_per_user(client, auth_headers, other_headers):
    assert create(client, auth_headers, "web").status_code == 201
    assert create(client, auth_headers, "web").status_code == 409
    assert create(client, other_headers, "web").status_code == 201  # names are per user


def test_blank_name_rejected(client, auth_headers):
    assert create(client, auth_headers, "   ").status_code == 422
    assert create(client, auth_headers, "x" * 101).status_code == 422


def test_requires_auth(client):
    assert client.get(API).status_code == 401
    assert client.post(API, json={"name": "x"}).status_code == 401


def test_cannot_see_or_delete_other_users_project(client, auth_headers, other_headers):
    project_id = create(client, auth_headers, "secret").json()["id"]
    assert client.get(f"{API}/{project_id}", headers=other_headers).status_code == 404
    assert client.delete(f"{API}/{project_id}", headers=other_headers).status_code == 404
    assert client.get(API, headers=other_headers).json() == []
    assert client.get(f"{API}/{project_id}", headers=auth_headers).status_code == 200


def test_missing_project_404(client, auth_headers):
    response = client.get(f"{API}/12345", headers=auth_headers)
    assert response.status_code == 404
    assert response.json()["error"] == {
        "code": "not_found",
        "message": "Project not found",
        "details": None,
    }
