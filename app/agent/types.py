"""Plain data types shared by the review agent's nodes."""

from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel, Field

from app.models.enums import Category, ReviewStatus, Severity

LineKind = Literal[" ", "+", "-"]


@dataclass(frozen=True)
class SourceLine:
    number: int | None  # line number in the new file; None for removed diff lines
    text: str
    kind: LineKind = " "


@dataclass
class CodeFile:
    path: str
    lines: list[SourceLine] = field(default_factory=list)

    @property
    def valid_lines(self) -> set[int]:
        return {line.number for line in self.lines if line.number is not None}


@dataclass(frozen=True)
class Chunk:
    index: int
    path: str
    language: str
    is_diff: bool
    lines: tuple[SourceLine, ...]

    @property
    def valid_lines(self) -> set[int]:
        return {line.number for line in self.lines if line.number is not None}


@dataclass(frozen=True)
class AgentInput:
    text: str
    is_diff: bool = False
    language: str | None = None
    filename: str | None = None


class Finding(BaseModel):
    file_path: str | None = None
    line_start: int = Field(ge=1)
    line_end: int = Field(ge=1)
    severity: Severity
    category: Category
    message: str = Field(min_length=1, max_length=2000)
    suggestion: str | None = Field(default=None, max_length=4000)


@dataclass
class AgentResult:
    status: ReviewStatus
    language: str
    findings: list[Finding] = field(default_factory=list)
    summary: str | None = None
    error: str | None = None
    dropped_findings: int = 0
    llm_calls: int = 0
