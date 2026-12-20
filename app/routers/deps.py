"""FastAPI dependencies shared by the routers (dependency injection lives here)."""

import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AuthenticationError, RateLimitError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models import User
from app.repositories.users import UserRepository

bearer_scheme = HTTPBearer(auto_error=False, description="Paste the access_token from /auth/login")

_AUTH_HEADERS = {"WWW-Authenticate": "Bearer"}


def get_settings_dep(request: Request) -> Settings:
    return request.app.state.settings


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
) -> User:
    if credentials is None:
        raise AuthenticationError("Not authenticated", headers=_AUTH_HEADERS)
    try:
        subject = decode_access_token(credentials.credentials, settings)
        user_id = int(subject)
    except (jwt.InvalidTokenError, ValueError) as exc:
        raise AuthenticationError("Invalid or expired token", headers=_AUTH_HEADERS) from exc
    user = UserRepository(db).get(user_id)
    if user is None:
        raise AuthenticationError("User no longer exists", headers=_AUTH_HEADERS)
    return user


def get_github_client(request: Request):
    return request.app.state.github_client


def get_review_agent(request: Request):
    return request.app.state.review_agent


def enforce_review_rate_limit(request: Request, user: User = Depends(get_current_user)) -> None:
    retry_after = request.app.state.rate_limiter.hit(f"user:{user.id}")
    if retry_after is not None:
        raise RateLimitError(
            f"Too many reviews; try again in {retry_after} seconds",
            details={"retry_after_seconds": retry_after},
            headers={"Retry-After": str(retry_after)},
        )
