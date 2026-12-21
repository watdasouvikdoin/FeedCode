from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import ApiToken, User
from app.routers.deps import get_session_user
from app.schemas.api_tokens import ApiTokenCreated, ApiTokenIn, ApiTokenOut
from app.schemas.common import ERROR_RESPONSES, ErrorOut
from app.services.api_tokens import ApiTokenService

router = APIRouter(prefix="/tokens", tags=["tokens"], responses=ERROR_RESPONSES)


def get_token_service(db: Session = Depends(get_db)) -> ApiTokenService:
    return ApiTokenService(db)


@router.post(
    "",
    response_model=ApiTokenCreated,
    status_code=status.HTTP_201_CREATED,
    responses={403: {"model": ErrorOut}, 409: {"model": ErrorOut}},
    summary="Create an API token for a script or bot (the token is shown only once)",
)
def create_token(
    body: ApiTokenIn,
    user: User = Depends(get_session_user),
    service: ApiTokenService = Depends(get_token_service),
) -> ApiTokenCreated:
    token, plain = service.create(user, body.name)
    return ApiTokenCreated(**ApiTokenOut.model_validate(token).model_dump(), token=plain)


@router.get(
    "",
    response_model=list[ApiTokenOut],
    responses={403: {"model": ErrorOut}},
    summary="List your API tokens (never the tokens themselves)",
)
def list_tokens(
    user: User = Depends(get_session_user),
    service: ApiTokenService = Depends(get_token_service),
) -> list[ApiToken]:
    return service.list(user)


@router.delete(
    "/{token_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={403: {"model": ErrorOut}},
    summary="Delete an API token; anything using it stops working at once",
)
def delete_token(
    token_id: int,
    user: User = Depends(get_session_user),
    service: ApiTokenService = Depends(get_token_service),
) -> Response:
    service.delete(user, token_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
