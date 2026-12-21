from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError
from app.core.security import generate_api_token, hash_api_token
from app.models import ApiToken, User
from app.repositories.api_tokens import ApiTokenRepository
from app.repositories.users import UserRepository

MAX_TOKENS_PER_USER = 10
PREFIX_LENGTH = 10  # "fc_" plus 7 characters: enough to tell tokens apart, useless for guessing


class ApiTokenService:
    def __init__(self, db: Session):
        self.db = db
        self.tokens = ApiTokenRepository(db)

    def create(self, owner: User, name: str) -> tuple[ApiToken, str]:
        """Return the stored token row and the plain token, which is never stored."""
        if self.tokens.count_for_user(owner.id) >= MAX_TOKENS_PER_USER:
            raise ConflictError(
                f"You already have {MAX_TOKENS_PER_USER} tokens; delete one to make another"
            )
        plain = generate_api_token()
        token = ApiToken(
            user_id=owner.id,
            name=name,
            prefix=plain[:PREFIX_LENGTH],
            token_hash=hash_api_token(plain),
        )
        self.tokens.add(token)
        self.db.commit()
        return token, plain

    def list(self, owner: User) -> list[ApiToken]:
        return self.tokens.list_for_user(owner.id)

    def delete(self, owner: User, token_id: int) -> None:
        token = self.tokens.get_for_user(token_id, owner.id)
        if token is None:
            raise NotFoundError("Token not found")
        self.tokens.delete(token)
        self.db.commit()

    def authenticate(self, plain: str) -> User | None:
        """Return the token's owner, or None if the token is unknown (or was deleted)."""
        token = self.tokens.get_by_hash(hash_api_token(plain))
        if token is None:
            return None
        token.last_used_at = datetime.now(UTC)
        self.db.commit()
        return UserRepository(self.db).get(token.user_id)
