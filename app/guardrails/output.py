"""Checks on what the model returns: JSON shape, enums, line ranges, non-empty text."""

import json
import re
from dataclasses import dataclass, field

from pydantic import ValidationError

from app.agent.types import Chunk, Finding

MAX_FINDINGS_PER_CHUNK = 50
_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


class LLMOutputError(ValueError):
    """The output as a whole is unusable (not JSON, wrong shape): worth one retry."""


@dataclass
class ParsedOutput:
    findings: list[Finding] = field(default_factory=list)
    summary: str | None = None
    dropped: int = 0


def _extract_json(raw: str) -> object:
    text = _FENCE_RE.sub("", raw.strip())
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except json.JSONDecodeError as exc:
                raise LLMOutputError(f"invalid JSON ({exc.msg})") from exc
        raise LLMOutputError("the answer did not contain a JSON object") from None


def _normalize(item: dict) -> dict:
    item = dict(item)
    for key in ("severity", "category"):
        if isinstance(item.get(key), str):
            item[key] = item[key].strip().lower()
    for key in ("message", "suggestion"):
        if isinstance(item.get(key), str):
            item[key] = item[key].strip() or None
    if item.get("line_end") is None:
        item["line_end"] = item.get("line_start")
    return item


def parse_llm_output(raw: str, chunk: Chunk) -> ParsedOutput:
    data = _extract_json(raw)
    if not isinstance(data, dict) or not isinstance(data.get("findings"), list):
        raise LLMOutputError('expected an object with a "findings" list')

    valid_lines = chunk.valid_lines
    result = ParsedOutput()
    summary = data.get("summary")
    if isinstance(summary, str) and summary.strip():
        result.summary = summary.strip()[:1000]

    for item in data["findings"][:MAX_FINDINGS_PER_CHUNK]:
        if not isinstance(item, dict):
            result.dropped += 1
            continue
        try:
            finding = Finding.model_validate(_normalize(item))
        except ValidationError:
            result.dropped += 1  # bad enum, empty message, non-integer line...
            continue
        start, end = sorted((finding.line_start, finding.line_end))
        if start not in valid_lines:
            result.dropped += 1  # points outside the submitted code: likely hallucinated
            continue
        if end not in valid_lines:
            end = start
        result.findings.append(
            finding.model_copy(
                update={"line_start": start, "line_end": end, "file_path": chunk.path}
            )
        )
    result.dropped += max(0, len(data["findings"]) - MAX_FINDINGS_PER_CHUNK)
    return result
