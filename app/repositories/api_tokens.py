from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import ApiToken


class ApiTokenRepository:
    def __init__(self, db: Session):
        self.db = db

    def add(self, token: ApiToken) -> ApiToken:
        self.db.add(token)
        self.db.flush()
        return token

    def get_by_hash(self, token_hash: str) -> ApiToken | None:
        return self.db.scalar(select(ApiToken).where(ApiToken.token_hash == token_hash))

    def get_for_user(self, token_id: int, user_id: int) -> ApiToken | None:
        return self.db.scalar(
            select(ApiToken).where(ApiToken.id == token_id, ApiToken.user_id == user_id)
        )

    def list_for_user(self, user_id: int) -> list[ApiToken]:
        stmt = select(ApiToken).where(ApiToken.user_id == user_id).order_by(ApiToken.id)
        return list(self.db.scalars(stmt))

    def count_for_user(self, user_id: int) -> int:
        return (
            self.db.scalar(
                select(func.count()).select_from(ApiToken).where(ApiToken.user_id == user_id)
            )
            or 0
        )

    def delete(self, token: ApiToken) -> None:
        self.db.delete(token)
        self.db.flush()
