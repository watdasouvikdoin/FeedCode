from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import User
from app.routers.deps import get_current_user
from app.schemas.common import ERROR_RESPONSES
from app.schemas.stats import StatsOut
from app.services.stats import StatsService

router = APIRouter(prefix="/stats", tags=["stats"], responses=ERROR_RESPONSES)


@router.get(
    "",
    response_model=StatsOut,
    summary="Your issue counts by severity and category, and the most common categories",
)
def get_stats(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> StatsOut:
    return StatsService(db).for_user(user)
