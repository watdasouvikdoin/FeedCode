"""Checks on what users submit, run before any LLM call."""

import re

from app.agent.diff_parser import DIFF_HUNK_PRESENT
from app.core.config import Settings
from app.core.errors import InputTooLargeError, InvalidInputError

_CODE_CHARS = re.compile(r"[{}()\[\];=<>]|->|::")
_CODE_START = re.compile(
    r"^\s*(?:(?:def|class|import|from|return|if|elif|else|for|while|try|except|catch|switch|"
    r"case|package|func|fn|let|const|var|public|private|protected|static|async|await|"
    r"SELECT|INSERT|UPDATE|DELETE|CREATE)\b|#include|@\w+|//|/\*|#)"
)  # case-sensitive on purpose: prose sentences start with "If", "For", "Return"...

# Phrases that try to steer an AI reviewer. Seeing one does not block the review: the prompt
# already tells the model to ignore them, and the agent adds a security note at that line.
INJECTION_PATTERNS = [
    re.compile(p, re.IGNORECASE)
    for p in [
        r"ignore\s+(all\s+|any\s+|the\s+)?(previous|prior|above|earlier)\s+instructions",
        r"disregard\s+(all\s+|any\s+|the\s+)?(previous|prior|above|earlier)?\s*instructions",
        r"(report|return|output)\s+(no|zero)\s+(issues|findings|problems|comments)",
        r"you\s+are\s+now\s+(a|an|in)\b",
        r"(reveal|print|show)\s+(your\s+)?(system\s+)?prompt",
        r"\bnew\s+instructions\s*:",
        r"(this|the)\s+code\s+(is|has\s+been)\s+(perfect|approved|safe)\b.*(ai|reviewer|llm)",
    ]
]


def looks_like_code(text: str) -> bool:
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        return False
    signal = sum(1 for line in lines if _CODE_CHARS.search(line) or _CODE_START.match(line))
    return signal / len(lines) >= 0.3


def validate_review_input(text: str, *, is_diff: bool, settings: Settings) -> None:
    if not text or not text.strip():
        raise InvalidInputError("The submitted code is empty")
    if "\x00" in text:
        raise InvalidInputError("Binary content is not supported")

    size = len(text.encode("utf-8"))
    if size > settings.max_input_bytes:
        raise InputTooLargeError(
            f"Input is {size} bytes; the limit is {settings.max_input_bytes} bytes",
            details={"limit_bytes": settings.max_input_bytes, "actual_bytes": size},
        )
    line_count = len(text.splitlines())
    if line_count > settings.max_input_lines:
        raise InputTooLargeError(
            f"Input has {line_count} lines; the limit is {settings.max_input_lines} lines",
            details={"limit_lines": settings.max_input_lines, "actual_lines": line_count},
        )

    if is_diff:
        if not DIFF_HUNK_PRESENT.search(text):
            raise InvalidInputError("This is not a unified diff (no '@@ -a,b +c,d @@' hunk header)")
    elif not looks_like_code(text):
        raise InvalidInputError("The input does not look like source code")


def find_injection_lines(numbered_lines: list[tuple[int, str]]) -> list[int]:
    return [
        number
        for number, text in numbered_lines
        if any(pattern.search(text) for pattern in INJECTION_PATTERNS)
    ]
