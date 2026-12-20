import re
from pathlib import PurePosixPath

EXTENSIONS = {
    ".py": "python",
    ".js": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".java": "java",
    ".go": "go",
    ".rb": "ruby",
    ".rs": "rust",
    ".c": "c",
    ".h": "c",
    ".cpp": "cpp",
    ".cc": "cpp",
    ".hpp": "cpp",
    ".cs": "csharp",
    ".php": "php",
    ".kt": "kotlin",
    ".swift": "swift",
    ".sql": "sql",
    ".sh": "shell",
}

# Ordered: the first language whose signals match wins.
_SIGNALS: list[tuple[str, list[str]]] = [
    (
        "java",
        [r"\bpublic\s+(static\s+)?(class|void|final)\b", r"System\.out\.", r"\bimport\s+java\."],
    ),
    ("go", [r"^package\s+\w+", r"\bfunc\s+\w*\(", r":="]),
    ("rust", [r"\bfn\s+\w+\(", r"\blet\s+mut\b", r"\bimpl\b"]),
    ("cpp", [r"#include\s*<", r"std::"]),
    (
        "python",
        [
            r"^\s*def\s+\w+\(.*\)\s*(->.*)?:",
            r"^\s*import\s+\w+",
            r"^\s*from\s+\w+\s+import",
            r"\bself\b",
        ],
    ),
    ("typescript", [r":\s*(string|number|boolean)\b", r"\binterface\s+\w+\s*\{"]),
    ("javascript", [r"\bfunction\b", r"\bconst\s+\w+\s*=", r"=>", r"console\.", r"\brequire\("]),
    ("php", [r"<\?php"]),
    ("ruby", [r"^\s*def\s+\w+\s*$", r"\bend\s*$", r"\bputs\b"]),
    ("sql", [r"^\s*(SELECT|INSERT|UPDATE|CREATE TABLE)\b"]),
]


def from_filename(filename: str | None) -> str | None:
    if not filename:
        return None
    return EXTENSIONS.get(PurePosixPath(filename).suffix.lower())


def detect_language(code: str, filename: str | None = None) -> str:
    by_name = from_filename(filename)
    if by_name:
        return by_name
    best, best_score = "unknown", 0
    for language, patterns in _SIGNALS:
        score = sum(1 for p in patterns if re.search(p, code, re.MULTILINE))
        if score > best_score:
            best, best_score = language, score
    return best
