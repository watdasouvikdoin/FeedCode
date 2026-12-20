from datetime import UTC, datetime, timedelta

import jwt

API = "/api/v1/auth"


def test_register_returns_user_without_password(client):
    response = client.post(
        f"{API}/register", json={"email": "New@Example.com", "password": "longenough"}
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "new@example.com"
    assert "password" not in body and "hashed_password" not in body


def test_register_duplicate_email_conflicts(client):
    payload = {"email": "dup@example.com", "password": "longenough"}
    assert client.post(f"{API}/register", json=payload).status_code == 201
    response = client.post(f"{API}/register", json={**payload, "email": "DUP@example.com"})
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


def test_register_rejects_short_password_and_bad_email(client):
    response = client.post(f"{API}/register", json={"email": "x@example.com", "password": "short"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
    assert (
        client.post(f"{API}/register", json={"email": "nope", "password": "longenough"}).status_code
        == 422
    )


def test_register_rejects_password_over_72_bytes(client):
    response = client.post(f"{API}/register", json={"email": "x@example.com", "password": "é" * 40})
    assert response.status_code == 422


def test_login_and_me(client, auth_headers):
    response = client.get(f"{API}/me", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["email"] == "alice@example.com"


def test_login_wrong_password(client, auth_headers):
    response = client.post(
        f"{API}/login", json={"email": "alice@example.com", "password": "wrong-pass"}
    )
    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Invalid email or password"


def test_login_unknown_email_same_message(client):
    response = client.post(
        f"{API}/login", json={"email": "ghost@example.com", "password": "whatever1"}
    )
    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Invalid email or password"


def test_me_requires_token(client):
    response = client.get(f"{API}/me")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert response.json()["error"]["code"] == "unauthorized"


def test_me_rejects_garbage_token(client):
    response = client.get(f"{API}/me", headers={"Authorization": "Bearer not.a.jwt"})
    assert response.status_code == 401


def _token(settings, **claims):
    now = datetime.now(UTC)
    payload = {
        "sub": "1",
        "iat": now,
        "exp": now + timedelta(minutes=5),
        "type": "access",
        **claims,
    }
    return jwt.encode(payload, settings.jwt_secret_key.get_secret_value(), algorithm="HS256")


def test_me_rejects_expired_token(client, settings, auth_headers):
    token = _token(settings, exp=datetime.now(UTC) - timedelta(seconds=1))
    assert client.get(f"{API}/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_me_rejects_token_signed_with_other_key(client, auth_headers):
    now = datetime.now(UTC)
    token = jwt.encode(
        {"sub": "1", "iat": now, "exp": now + timedelta(minutes=5), "type": "access"},
        "attacker-key-attacker-key-attacker-key",
        algorithm="HS256",
    )
    assert client.get(f"{API}/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_me_rejects_unsigned_alg_none_token(client, auth_headers):
    token = jwt.encode({"sub": "1", "type": "access"}, key=None, algorithm="none")
    assert client.get(f"{API}/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_me_rejects_token_for_deleted_user(client, settings, auth_headers):
    token = _token(settings, sub="999")
    assert client.get(f"{API}/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401
