"""The review agent: a small LangGraph state machine.

prepare ──▶ review ──▶ validate ──┬──▶ aggregate ──▶ END
              ▲                   │
              └──── retry once ───┤ (invalid JSON for some chunk)
                                  └──▶ END (failed: invalid twice, or LLM unavailable)
"""

import logging
from typing import TypedDict

from langgraph.graph import END, StateGraph

from app.agent.diff_parser import parse_unified_diff, snippet_as_file
from app.agent.language import detect_language, from_filename
from app.agent.llm import LLMUnavailableError, ReviewLLM
from app.agent.prompts import SYSTEM_PROMPT, build_user_prompt
from app.agent.types import AgentInput, AgentResult, Chunk, CodeFile, Finding
from app.guardrails.input import find_injection_lines
from app.guardrails.output import LLMOutputError, parse_llm_output
from app.models.enums import Category, ReviewStatus, Severity

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 2  # first try + one retry with the error message


class ReviewState(TypedDict, total=False):
    request: AgentInput
    language: str
    chunks: list[Chunk]
    pending: list[int]  # chunk indexes that still need a usable answer
    feedback: dict[int, str]  # chunk index -> why its last answer was rejected
    raw: dict[int, str]
    findings: list[Finding]
    summaries: list[str]
    injection_lines: list[tuple[str, int]]
    attempts: int
    llm_calls: int
    dropped: int
    error: str | None
    summary: str


def _split(file: CodeFile, language: str, is_diff: bool, max_lines: int, start: int) -> list[Chunk]:
    """Split a file into chunks of at most `max_lines` numbered lines."""
    chunks, current, numbered = [], [], 0
    for line in file.lines:
        current.append(line)
        if line.number is not None:
            numbered += 1
        if numbered >= max_lines:
            chunks.append(current)
            current, numbered = [], 0
    if any(line.number is not None for line in current):
        chunks.append(current)
    return [
        Chunk(index=start + i, path=file.path, language=language, is_diff=is_diff, lines=tuple(c))
        for i, c in enumerate(chunks)
    ]


def _overlaps(a: Finding, b: Finding) -> bool:
    return a.file_path == b.file_path and a.line_start <= b.line_end and b.line_start <= a.line_end


def deduplicate(findings: list[Finding]) -> list[Finding]:
    """Sort by severity, then drop findings that repeat an overlapping finding of the same
    category (keeping the more severe one)."""
    ordered = sorted(
        findings,
        key=lambda f: (Severity(f.severity).rank, f.file_path or "", f.line_start, f.line_end),
    )
    kept: list[Finding] = []
    for finding in ordered:
        duplicate = any(k.category == finding.category and _overlaps(k, finding) for k in kept)
        if not duplicate:
            kept.append(finding)
    return kept


def build_summary(findings: list[Finding], model_summaries: list[str], files: int) -> str:
    if not findings:
        return "No issues found. " + (model_summaries[0] if model_summaries else "").strip()
    counts = {s: 0 for s in Severity}
    for finding in findings:
        counts[Severity(finding.severity)] += 1
    breakdown = ", ".join(f"{n} {s.value}" for s, n in counts.items() if n)
    where = f" across {files} files" if files > 1 else ""
    first = f"Found {len(findings)} issue(s){where}: {breakdown}."
    top = findings[0]
    second = f"Most important: {top.message.rstrip('.')} (line {top.line_start})."
    if len(model_summaries) == 1:
        return f"{first} {model_summaries[0]}"
    return f"{first} {second}"


class ReviewAgent:
    def __init__(self, llm: ReviewLLM, chunk_max_lines: int = 200):
        self.llm = llm
        self.chunk_max_lines = chunk_max_lines
        self.graph = self._build_graph()

    @property
    def model_name(self) -> str:
        return self.llm.model_name

    # --- nodes ---------------------------------------------------------------------------

    def prepare(self, state: ReviewState) -> ReviewState:
        request = state["request"]
        if request.is_diff:
            files = parse_unified_diff(request.text)
            language = (
                request.language
                or from_filename(files[0].path)
                or detect_language("\n".join(line.text for line in files[0].lines))
            )
        else:
            files = [snippet_as_file(request.text, request.filename or "snippet")]
            language = request.language or detect_language(request.text, request.filename)

        chunks: list[Chunk] = []
        for file in files:
            file_language = (
                request.language or from_filename(file.path) or language
                if request.is_diff
                else language
            )
            chunks += _split(
                file, file_language, request.is_diff, self.chunk_max_lines, len(chunks)
            )

        injection_lines = []
        for file in files:
            numbered = [(line.number, line.text) for line in file.lines if line.number is not None]
            injection_lines += [(file.path, n) for n in find_injection_lines(numbered)]

        return {
            "language": language.lower(),
            "chunks": chunks,
            "pending": [c.index for c in chunks],
            "feedback": {},
            "raw": {},
            "findings": [],
            "summaries": [],
            "injection_lines": injection_lines,
            "attempts": 0,
            "llm_calls": 0,
            "dropped": 0,
            "error": None,
        }

    def review(self, state: ReviewState) -> ReviewState:
        raw = dict(state["raw"])
        calls = state["llm_calls"]
        for index in state["pending"]:
            chunk = state["chunks"][index]
            prompt = build_user_prompt(chunk, state["feedback"].get(index))
            calls += 1
            try:
                raw[index] = self.llm.generate(SYSTEM_PROMPT, prompt)
            except LLMUnavailableError as exc:
                logger.warning("LLM unavailable: %s", exc)
                return {"error": f"The review model is unavailable: {exc}", "llm_calls": calls}
        return {"raw": raw, "attempts": state["attempts"] + 1, "llm_calls": calls}

    def validate(self, state: ReviewState) -> ReviewState:
        findings = list(state["findings"])
        summaries = list(state["summaries"])
        feedback: dict[int, str] = {}
        dropped = state["dropped"]
        for index in state["pending"]:
            chunk = state["chunks"][index]
            try:
                parsed = parse_llm_output(state["raw"][index], chunk)
            except LLMOutputError as exc:
                feedback[index] = str(exc)
                continue
            findings += parsed.findings
            dropped += parsed.dropped
            if parsed.summary:
                summaries.append(parsed.summary)

        update: ReviewState = {
            "findings": findings,
            "summaries": summaries,
            "feedback": feedback,
            "pending": sorted(feedback),
            "dropped": dropped,
        }
        if feedback and state["attempts"] >= MAX_ATTEMPTS:
            reason = next(iter(feedback.values()))
            update["error"] = f"The model returned unusable output twice ({reason})"
        return update

    def aggregate(self, state: ReviewState) -> ReviewState:
        findings = list(state["findings"])
        for path, line in state["injection_lines"]:
            findings.append(
                Finding(
                    file_path=path,
                    line_start=line,
                    line_end=line,
                    severity=Severity.MINOR,
                    category=Category.SECURITY,
                    message="This line contains text aimed at an AI reviewer (possible prompt "
                    "injection). FeedCode ignored it.",
                    suggestion="Remove instructions addressed to reviewers or tools from the code.",
                )
            )
        findings = deduplicate(findings)
        files = len({c.path for c in state["chunks"]})
        return {"findings": findings, "summary": build_summary(findings, state["summaries"], files)}

    # --- wiring --------------------------------------------------------------------------

    @staticmethod
    def _after_review(state: ReviewState) -> str:
        return "failed" if state.get("error") else "validate"

    @staticmethod
    def _after_validate(state: ReviewState) -> str:
        if state.get("error"):
            return "failed"
        return "retry" if state["pending"] else "aggregate"

    def _build_graph(self):
        graph = StateGraph(ReviewState)
        graph.add_node("prepare", self.prepare)
        graph.add_node("review", self.review)
        graph.add_node("validate", self.validate)
        graph.add_node("aggregate", self.aggregate)
        graph.set_entry_point("prepare")
        graph.add_edge("prepare", "review")
        graph.add_conditional_edges(
            "review", self._after_review, {"validate": "validate", "failed": END}
        )
        graph.add_conditional_edges(
            "validate",
            self._after_validate,
            {"retry": "review", "aggregate": "aggregate", "failed": END},
        )
        graph.add_edge("aggregate", END)
        return graph.compile()

    def run(self, request: AgentInput) -> AgentResult:
        state: ReviewState = self.graph.invoke({"request": request})
        language = state.get("language", request.language or "unknown")
        if state.get("error"):
            return AgentResult(
                status=ReviewStatus.FAILED,
                language=language,
                error=state["error"],
                llm_calls=state.get("llm_calls", 0),
            )
        return AgentResult(
            status=ReviewStatus.COMPLETED,
            language=language,
            findings=state["findings"],
            summary=state["summary"],
            dropped_findings=state["dropped"],
            llm_calls=state["llm_calls"],
        )
