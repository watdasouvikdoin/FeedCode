from enum import StrEnum


class Severity(StrEnum):
    CRITICAL = "critical"
    MAJOR = "major"
    MINOR = "minor"
    INFO = "info"

    @property
    def rank(self) -> int:
        """Lower is more severe; used for sorting."""
        return list(Severity).index(self)


class Category(StrEnum):
    BUG = "bug"
    SECURITY = "security"
    PERFORMANCE = "performance"
    STYLE = "style"
    TESTING = "testing"
    MAINTAINABILITY = "maintainability"


class SourceType(StrEnum):
    SNIPPET = "snippet"
    DIFF = "diff"
    GITHUB_PR = "github_pr"


class ReviewStatus(StrEnum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
