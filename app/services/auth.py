from functools import cache

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AuthenticationError, ConflictError
from app.core.security import create_access_token, hash_password, verify_password
from app.models import User
from app.repositories.users import UserRepository
from app.schemas.auth import TokenOut


@cache
def _dummy_hash(rounds: int) -> str:
    return hash_password("dummy-password-for-timing", rounds)


class AuthService:
    def __init__(self, db: Session, settings: Settings):
        self.db = db
        self.settings = settings
        self.users = UserRepository(db)

    def register(self, email: str, password: str) -> User:
        email = email.lower()
        if self.users.get_by_email(email) is not None:
            raise ConflictError("An account with this email already exists")
        user = User(
            email=email, hashed_password=hash_password(password, self.settings.bcrypt_rounds)
        )
        try:
            self.users.add(user)
            self.db.commit()
        except IntegrityError as exc:  # two concurrent registrations with the same email
            self.db.rollback()
            raise ConflictError("An account with this email already exists") from exc
        return user

    def login(self, email: str, password: str) -> TokenOut:
        user = self.users.get_by_email(email.lower())
        if user is None:
            # Hash anyway so "unknown email" and "wrong password" take the same time.
            verify_password(password, _dummy_hash(self.settings.bcrypt_rounds))
            raise AuthenticationError("Invalid email or password")
        if not verify_password(password, user.hashed_password):
            raise AuthenticationError("Invalid email or password")
        token, expires_in = create_access_token(str(user.id), self.settings)
        return TokenOut(access_token=token, expires_in=expires_in)
