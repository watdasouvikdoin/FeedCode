from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.session import get_db
from app.models import User
from app.routers.deps import get_current_user, get_settings_dep
from app.schemas.auth import LoginIn, RegisterIn, TokenOut, UserOut
from app.schemas.common import ErrorOut
from app.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


def get_auth_service(
    db: Session = Depends(get_db), settings: Settings = Depends(get_settings_dep)
) -> AuthService:
    return AuthService(db, settings)


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"model": ErrorOut}, 422: {"model": ErrorOut}},
    summary="Create an account",
)
def register(body: RegisterIn, service: AuthService = Depends(get_auth_service)) -> User:
    return service.register(body.email, body.password)


@router.post(
    "/login",
    response_model=TokenOut,
    responses={401: {"model": ErrorOut}},
    summary="Exchange email and password for a JWT access token",
)
def login(body: LoginIn, service: AuthService = Depends(get_auth_service)) -> TokenOut:
    return service.login(body.email, body.password)


@router.get(
    "/me", response_model=UserOut, responses={401: {"model": ErrorOut}}, summary="Current user"
)
def me(user: User = Depends(get_current_user)) -> User:
    return user
