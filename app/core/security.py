"""Password hashing (bcrypt), JWT access tokens (PyJWT) and API tokens."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from app.core.config import Settings

BCRYPT_MAX_BYTES = 72  # bcrypt ignores (newer versions reject) anything longer


def hash_password(password: str, rounds: int = 12) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=rounds)).decode()


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except ValueError:  # malformed hash or over-long password
        return False


def create_access_token(subject: str, settings: Settings) -> tuple[str, int]:
    """Return (token, expires_in_seconds)."""
    now = datetime.now(UTC)
    expires_in = settings.access_token_expire_minutes * 60
    payload = {
        "sub": subject,
        "iat": now,
        "exp": now + timedelta(seconds=expires_in),
        "type": "access",
    }
    token = jwt.encode(
        payload, settings.jwt_secret_key.get_secret_value(), algorithm=settings.jwt_algorithm
    )
    return token, expires_in


def decode_access_token(token: str, settings: Settings) -> str:
    """Return the subject (user id). Raises jwt.InvalidTokenError on any problem."""
    payload = jwt.decode(
        token,
        settings.jwt_secret_key.get_secret_value(),
        algorithms=[settings.jwt_algorithm],  # pinned: never trust the token's own "alg"
        options={"require": ["exp", "iat", "sub"]},
    )
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("wrong token type")
    return str(payload["sub"])


# --- API tokens -------------------------------------------------------------------------

API_TOKEN_PREFIX = "fc_"  # noqa: S105 (a public marker, not a secret)


def generate_api_token() -> str:
    """A random token with 256 bits of entropy, e.g. fc_Xk3...; the prefix makes it easy to spot."""
    return API_TOKEN_PREFIX + secrets.token_urlsafe(32)


def hash_api_token(token: str) -> str:
    """SHA-256, not bcrypt: the token is random and long, so a fast hash is safe and lookups stay
    cheap on every request. bcrypt exists to slow down guessing of short human passwords."""
    return hashlib.sha256(token.encode()).hexdigest()


def is_api_token(credential: str) -> bool:
    return credential.startswith(API_TOKEN_PREFIX)
