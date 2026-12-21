from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ApiTokenIn(BaseModel):
    name: str = Field(min_length=1, max_length=100, examples=["github-action"])

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("name must not be blank")
        return value


class ApiTokenOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    prefix: str = Field(description="The first characters of the token, to tell tokens apart")
    created_at: datetime
    last_used_at: datetime | None


class ApiTokenCreated(ApiTokenOut):
    token: str = Field(description="The full token. It is shown only this once; store it now.")
