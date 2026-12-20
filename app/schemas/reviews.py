from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import Category, ReviewStatus, Severity, SourceType

HARD_BODY_LIMIT = 1_000_000  # characters; the configurable size guardrail is far lower

_EXAMPLE_CODE = (
    "def get_user(db, name):\n"
    "    return db.execute(f\"SELECT * FROM users WHERE name = '{name}'\")\n"
)


class ReviewCreate(BaseModel):
    """Send exactly one of `code` or `diff`."""

    code: str | None = Field(default=None, max_length=HARD_BODY_LIMIT, examples=[_EXAMPLE_CODE])
    diff: str | None = Field(default=None, max_length=HARD_BODY_LIMIT)
    language: str | None = Field(
        default=None, max_length=32, pattern=r"^[A-Za-z0-9+#._-]+$", examples=["python"]
    )
    filename: str | None = Field(default=None, max_length=255, examples=["users.py"])
    project_id: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def exactly_one_input(self) -> "ReviewCreate":
        if (self.code is None) == (self.diff is None):
            raise ValueError("Provide exactly one of 'code' or 'diff'")
        return self


class GitHubPRReviewCreate(BaseModel):
    pr_url: str = Field(max_length=300, examples=["https://github.com/octocat/Hello-World/pull/1"])
    project_id: int | None = Field(default=None, ge=1)


class CommentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    file_path: str | None
    line_start: int
    line_end: int
    severity: Severity
    category: Category
    message: str
    suggestion: str | None


class ReviewSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int | None
    source_type: SourceType
    language: str | None
    filename: str | None
    status: ReviewStatus
    summary: str | None
    model_name: str | None
    latency_ms: int | None
    created_at: datetime
    comment_count: int
    worst_severity: Severity | None


class ReviewOut(ReviewSummaryOut):
    source_url: str | None
    input_text: str
    input_truncated: bool
    error_message: str | None
    comments: list[CommentOut]


class ReviewPage(BaseModel):
    items: list[ReviewSummaryOut]
    total: int
    limit: int
    offset: int
