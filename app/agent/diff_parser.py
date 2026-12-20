"""Parse a unified diff (git diff / GitHub .diff) into files with real new-file line numbers.

Only lines that exist in the new version get a number (added '+' and context ' ' lines);
removed '-' lines are kept for context but cannot be commented on.
"""

import re

from app.agent.types import CodeFile, SourceLine

HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
DIFF_HUNK_PRESENT = re.compile(r"^@@ -\d+(?:,\d+)? \+\d+(?:,\d+)? @@", re.MULTILINE)


class DiffParseError(ValueError):
    pass


def _clean_path(raw: str) -> str:
    path = raw.strip().split("\t")[0]
    if path.startswith(("a/", "b/")):
        path = path[2:]
    return path


def parse_unified_diff(diff: str) -> list[CodeFile]:
    files: list[CodeFile] = []
    current: CodeFile | None = None
    old_path: str | None = None
    new_line: int | None = None
    old_left = new_left = 0  # lines still expected in the current hunk
    in_hunk = False

    for raw in diff.splitlines():
        if raw.startswith("diff --git "):
            current, in_hunk, old_path = None, False, None
            continue
        if raw.startswith("--- ") and not in_hunk:
            old_path = _clean_path(raw[4:])
            continue
        if raw.startswith("+++ ") and not in_hunk:
            new_path = _clean_path(raw[4:])
            if new_path == "/dev/null":  # file deleted: nothing left to review
                current = None
            else:
                current = CodeFile(path=new_path)
                files.append(current)
            continue
        hunk = HUNK_RE.match(raw)
        if hunk:
            if current is None and old_path is None and not files:
                # A bare hunk without file headers: review it as a single unnamed file.
                current = CodeFile(path="diff")
                files.append(current)
            old_left = int(hunk.group(2) or 1)
            new_left = int(hunk.group(4) or 1)
            new_line = int(hunk.group(3))
            in_hunk = current is not None
            continue
        if not in_hunk or current is None or new_line is None:
            continue
        if raw.startswith("\\"):  # "\ No newline at end of file"
            continue
        if raw.startswith("+"):
            current.lines.append(SourceLine(new_line, raw[1:], "+"))
            new_line += 1
            new_left -= 1
        elif raw.startswith("-"):
            current.lines.append(SourceLine(None, raw[1:], "-"))
            old_left -= 1
        elif raw.startswith(" ") or raw == "":
            current.lines.append(SourceLine(new_line, raw[1:], " "))
            new_line += 1
            new_left -= 1
            old_left -= 1
        else:  # anything else ends the hunk
            in_hunk = False
        if old_left <= 0 and new_left <= 0:
            in_hunk = False

    files = [f for f in files if any(line.kind == "+" for line in f.lines)]
    if not files:
        raise DiffParseError("No added or changed lines found in the diff")
    return files


def snippet_as_file(code: str, path: str) -> CodeFile:
    return CodeFile(
        path=path,
        lines=[SourceLine(i, text) for i, text in enumerate(code.splitlines(), start=1)],
    )
