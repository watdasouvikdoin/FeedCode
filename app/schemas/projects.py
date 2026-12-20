from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProjectIn(BaseModel):
    name: str = Field(min_length=1, max_length=100, examples=["payments-service"])

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("name must not be blank")
        return value


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    created_at: datetime
