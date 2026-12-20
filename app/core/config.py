"""Application settings, loaded from environment variables (and a local .env file).

Every value here can be overridden with an env var of the same name in upper case,
for example DATABASE_URL or JWT_SECRET_KEY. Nothing secret has a usable default.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEV_SECRET = "dev-only-insecure-secret-change-me"  # noqa: S105 - rejected outside development


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "FeedCode"
    environment: Literal["development", "test", "production"] = "development"
    log_level: str = "INFO"

    # Database: SQLite for quick local runs and tests, PostgreSQL everywhere else.
    database_url: str = "sqlite:///./feedcode.db"

    # Auth
    jwt_secret_key: SecretStr = SecretStr(_DEV_SECRET)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=60, ge=1)
    bcrypt_rounds: int = Field(default=12, ge=4, le=16)

    # LLM
    llm_provider: Literal["fake", "gemini"] = "fake"
    google_api_key: SecretStr | None = None
    gemini_model: str = "gemini-3.5-flash-lite"
    llm_timeout_seconds: float = 60.0

    # Guardrails
    max_input_lines: int = Field(default=500, ge=1)
    max_input_bytes: int = Field(default=40_000, ge=1)
    chunk_max_lines: int = Field(default=200, ge=20)
    stored_input_max_chars: int = Field(default=10_000, ge=100)

    # Per-user rate limit on POST /reviews (in-memory, per process)
    rate_limit_requests: int = Field(default=10, ge=1)
    rate_limit_window_seconds: int = Field(default=60, ge=1)

    # GitHub PR reviews (optional token only raises the API rate limit)
    github_token: SecretStr | None = None
    github_api_url: str = "https://api.github.com"

    # Browser origins allowed to call the API (comma-separated), e.g. the web frontend
    cors_origins: str = "http://localhost:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]

    @field_validator("google_api_key", "github_token", mode="before")
    @classmethod
    def empty_secret_is_none(cls, value: object) -> object:
        return None if value in ("", None) else value

    @field_validator("jwt_secret_key", mode="before")
    @classmethod
    def empty_jwt_secret_uses_dev_default(cls, value: object) -> object:
        return _DEV_SECRET if value in ("", None) else value

    @field_validator("database_url")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        """Neon/Render hand out postgres:// or postgresql:// URLs; use the psycopg 3 driver."""
        for prefix in ("postgres://", "postgresql://"):
            if value.startswith(prefix):
                return "postgresql+psycopg://" + value.removeprefix(prefix)
        return value

    @model_validator(mode="after")
    def check_production_safety(self) -> "Settings":
        if self.environment == "production":
            if self.jwt_secret_key.get_secret_value() == _DEV_SECRET:
                raise ValueError("JWT_SECRET_KEY must be set in production")
            if len(self.jwt_secret_key.get_secret_value()) < 32:
                raise ValueError("JWT_SECRET_KEY must be at least 32 characters")
        if self.llm_provider == "gemini" and self.google_api_key is None:
            raise ValueError("GOOGLE_API_KEY is required when LLM_PROVIDER=gemini")
        return self

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()
