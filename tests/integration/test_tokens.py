"""API tokens: created with a password login, usable anywhere a login token is."""

API = "/api/v1/tokens"


def make_token(client, headers, name="ci-bot"):
    response = client.post(API, json={"name": name}, headers=headers)
    assert response.status_code == 201
    return response.json()


def bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_create_shows_token_once_and_list_hides_it(client, auth_headers):
    created = make_token(client, auth_headers, "  github-action  ")
    assert created["name"] == "github-action"
    assert created["token"].startswith("fc_")
    assert created["token"].startswith(created["prefix"])
    assert created["last_used_at"] is None

    listed = client.get(API, headers=auth_headers).json()
    assert [t["id"] for t in listed] == [created["id"]]
    assert "token" not in listed[0]


def test_token_works_for_the_api_and_records_last_use(client, auth_headers):
    token = make_token(client, auth_headers)["token"]
    me = client.get("/api/v1/auth/me", headers=bearer(token))
    assert me.status_code == 200
    assert me.json()["email"] == "alice@example.com"

    review = client.post(
        "/api/v1/reviews",
        json={"code": "def add(a, b):\n    return a + b\n", "language": "python"},
        headers=bearer(token),
    )
    assert review.status_code == 201

    listed = client.get(API, headers=auth_headers).json()
    assert listed[0]["last_used_at"] is not None


def test_deleted_or_unknown_token_is_rejected(client, auth_headers):
    created = make_token(client, auth_headers)
    assert client.delete(f"{API}/{created['id']}", headers=auth_headers).status_code == 204
    assert client.get("/api/v1/auth/me", headers=bearer(created["token"])).status_code == 401
    assert client.get("/api/v1/auth/me", headers=bearer("fc_not-a-real-token")).status_code == 401


def test_token_cannot_manage_tokens(client, auth_headers):
    token = make_token(client, auth_headers)["token"]
    for method, url in [("post", API), ("get", API), ("delete", f"{API}/1")]:
        response = client.request(method, url, json={"name": "x"}, headers=bearer(token))
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "forbidden"


def test_tokens_are_private_to_their_owner(client, auth_headers, other_headers):
    created = make_token(client, auth_headers)
    assert client.get(API, headers=other_headers).json() == []
    assert client.delete(f"{API}/{created['id']}", headers=other_headers).status_code == 404

    # Bob's token sees Bob's data, not Alice's.
    bob_token = make_token(client, other_headers)["token"]
    me = client.get("/api/v1/auth/me", headers=bearer(bob_token)).json()
    assert me["email"] == "bob@example.com"


def test_token_limit(client, auth_headers):
    for i in range(10):
        make_token(client, auth_headers, f"t{i}")
    response = client.post(API, json={"name": "one-too-many"}, headers=auth_headers)
    assert response.status_code == 409


def test_requires_auth_and_valid_name(client, auth_headers):
    assert client.get(API).status_code == 401
    assert client.post(API, json={"name": "   "}, headers=auth_headers).status_code == 422
    assert client.post(API, json={"name": "x" * 101}, headers=auth_headers).status_code == 422
