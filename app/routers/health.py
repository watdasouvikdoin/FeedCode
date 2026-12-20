import logging

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.common import HealthOut

router = APIRouter(tags=["health"])
logger = logging.getLogger(__name__)


@router.get(
    "/health",
    response_model=HealthOut,
    responses={503: {"model": HealthOut, "description": "Database unreachable"}},
    summary="Liveness and database check",
)
def health(db: Session = Depends(get_db)) -> HealthOut | JSONResponse:
    try:
        db.execute(text("SELECT 1"))
    except Exception:  # any driver error means the DB is not usable
        logger.exception("Health check: database unreachable")
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=HealthOut(status="degraded", database="unavailable").model_dump(),
        )
    return HealthOut(status="ok", database="ok")
