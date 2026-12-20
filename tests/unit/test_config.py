import pytest
from pydantic import ValidationError

from tests.conftest import make_settings


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("postgres://u:p@h/db", "postgresql+psycopg://u:p@h/db"),
        ("postgresql://u:p@h/db?sslmode=require", "postgresql+psycopg://u:p@h/db?sslmode=require"),
        ("postgresql+psycopg://u:p@h/db", "postgresql+psycopg://u:p@h/db"),
        ("sqlite://", "sqlite://"),
    ],
)
def test_database_url_normalized(raw, expected):
    assert make_settings(database_url=raw).database_url == expected


def test_production_requires_real_jwt_secret():
    with pytest.raises(ValidationError):
        make_settings(environment="production", jwt_secret_key="")


def test_production_rejects_short_secret():
    with pytest.raises(ValidationError):
        make_settings(environment="production", jwt_secret_key="short")


def test_gemini_requires_api_key():
    with pytest.raises(ValidationError):
        make_settings(llm_provider="gemini", google_api_key="")
