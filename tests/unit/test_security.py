import jwt
import pytest

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from tests.conftest import make_settings


def test_hash_and_verify_roundtrip():
    hashed = hash_password("secret-pass", rounds=4)
    assert hashed != "secret-pass"
    assert verify_password("secret-pass", hashed)
    assert not verify_password("other-pass", hashed)


def test_verify_handles_malformed_hash():
    assert verify_password("x", "not-a-bcrypt-hash") is False


def test_token_roundtrip():
    settings = make_settings()
    token, expires_in = create_access_token("42", settings)
    assert expires_in == settings.access_token_expire_minutes * 60
    assert decode_access_token(token, settings) == "42"


def test_refresh_type_token_rejected():
    settings = make_settings()
    token = jwt.encode(
        {"sub": "1", "iat": 0, "exp": 4_000_000_000, "type": "refresh"},
        settings.jwt_secret_key.get_secret_value(),
        algorithm="HS256",
    )
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(token, settings)
