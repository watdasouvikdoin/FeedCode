"""Run the review agent over eval/dataset and measure it.

    uv run python -m eval.run_eval                     # provider from settings (.env)
    uv run python -m eval.run_eval --provider fake     # offline rule-based baseline
    uv run python -m eval.run_eval --provider gemini --delay 7

Metrics
- recall: share of seeded issues found. A finding counts if its line range is within
  +/-1 line of the seeded line AND its category is one the case accepts.
- location recall: same, ignoring the category (did it point at the right line at all?).
- false-positive rate: share of clean snippets with at least one finding of severity
  minor or higher (info-level suggestions are not counted as false positives).
- latency: wall time of the whole agent run per snippet (all LLM calls + parsing).

Results are merged into eval/results.json (one entry per model) and eval/results.md.
"""

import argparse
import json
import statistics
import sys
import time
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from app.agent.factory import build_llm
from app.agent.graph import ReviewAgent
from app.agent.types import AgentInput, Finding
from app.core.config import Settings
from app.models.enums import ReviewStatus

ROOT = Path(__file__).parent
DATASET = ROOT / "dataset"
LINE_TOLERANCE = 1
FALSE_POSITIVE_SEVERITIES = {"critical", "major", "minor"}


@dataclass
class Expected:
    line: int
    categories: list[str]
    issue: str


@dataclass
class Case:
    id: str
    code: str
    filename: str
    language: str
    expected: list[Expected]

    @property
    def is_clean(self) -> bool:
        return not self.expected


@dataclass
class CaseResult:
    id: str
    status: str
    latency_ms: int
    expected: int
    found: int
    found_location_only: int
    findings: int
    false_positive_findings: int
    missed: list[str] = field(default_factory=list)
    error: str | None = None


def resolve_line(code: str, anchor: str, case_id: str) -> int:
    matches = [i for i, line in enumerate(code.splitlines(), start=1) if anchor in line]
    if len(matches) != 1:
        raise ValueError(f"{case_id}: anchor {anchor!r} matched {len(matches)} lines")
    return matches[0]


def load_cases(dataset: Path = DATASET) -> list[Case]:
    manifest = json.loads((dataset / "cases.json").read_text())
    cases = []
    for raw in manifest["cases"]:
        code = (dataset / "snippets" / raw["file"]).read_text()
        expected = [
            Expected(resolve_line(code, e["anchor"], raw["id"]), e["categories"], e["issue"])
            for e in raw["expected"]
        ]
        cases.append(Case(raw["id"], code, raw["filename"], raw["language"], expected))
    return cases


def _hits(expected: Expected, finding: Finding) -> bool:
    return finding.line_start - LINE_TOLERANCE <= expected.line <= finding.line_end + LINE_TOLERANCE


def score_case(case: Case, status: str, findings: list[Finding], latency_ms: int, error=None):
    found = found_location = 0
    missed = []
    for exp in case.expected:
        located = [f for f in findings if _hits(exp, f)]
        if any(str(f.category) in exp.categories for f in located):
            found += 1
        else:
            missed.append(exp.issue)
        if located:
            found_location += 1
    fp = (
        sum(1 for f in findings if str(f.severity) in FALSE_POSITIVE_SEVERITIES)
        if case.is_clean
        else 0
    )
    return CaseResult(
        id=case.id,
        status=status,
        latency_ms=latency_ms,
        expected=len(case.expected),
        found=found,
        found_location_only=found_location,
        findings=len(findings),
        false_positive_findings=fp,
        missed=missed,
        error=error,
    )


def summarize(results: list[CaseResult], cases: list[Case]) -> dict:
    by_id = {c.id: c for c in cases}
    seeded = [r for r in results if not by_id[r.id].is_clean]
    clean = [r for r in results if by_id[r.id].is_clean]
    total_expected = sum(r.expected for r in seeded)
    latencies = [r.latency_ms for r in results if r.status == ReviewStatus.COMPLETED]
    clean_done = [r for r in clean if r.status == ReviewStatus.COMPLETED]
    return {
        "cases": len(results),
        "seeded_cases": len(seeded),
        "seeded_issues": total_expected,
        "clean_cases": len(clean),
        "issues_found": sum(r.found for r in seeded),
        "recall": round(sum(r.found for r in seeded) / total_expected, 3)
        if total_expected
        else None,
        "location_recall": round(sum(r.found_location_only for r in seeded) / total_expected, 3)
        if total_expected
        else None,
        # Only clean snippets that were actually reviewed can show a false positive.
        "false_positive_rate": round(
            sum(1 for r in clean_done if r.false_positive_findings) / len(clean_done), 3
        )
        if clean_done
        else None,
        "clean_cases_reviewed": len(clean_done),
        "failed_reviews": sum(1 for r in results if r.status != ReviewStatus.COMPLETED),
        "avg_latency_ms": round(statistics.mean(latencies)) if latencies else None,
        "p95_latency_ms": round(sorted(latencies)[max(0, int(len(latencies) * 0.95) - 1)])
        if latencies
        else None,
    }


def run(agent: ReviewAgent, cases: list[Case], delay: float = 0.0, verbose: bool = True):
    results = []
    for i, case in enumerate(cases):
        if i and delay:
            time.sleep(delay)  # stay under free-tier requests-per-minute limits
        started = time.perf_counter()
        outcome = agent.run(
            AgentInput(text=case.code, language=case.language, filename=case.filename)
        )
        latency = int((time.perf_counter() - started) * 1000)
        result = score_case(case, str(outcome.status), outcome.findings, latency, outcome.error)
        results.append(result)
        if verbose:
            mark = (
                "ok "
                if result.found == result.expected and not result.false_positive_findings
                else "-- "
            )
            print(
                f"{mark}{case.id:28s} found {result.found}/{result.expected}  "
                f"findings={result.findings}  {latency} ms  {result.status}",
                file=sys.stderr,
            )
    return results


def write_outputs(model: str, summary: dict, results: list[CaseResult], out_dir: Path) -> None:
    json_path = out_dir / "results.json"
    runs = json.loads(json_path.read_text()) if json_path.exists() else {}
    runs[model] = {
        "run_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "summary": summary,
        "cases": [asdict(r) for r in results],
    }
    json_path.write_text(json.dumps(runs, indent=2) + "\n")
    render_markdown(runs, out_dir)


def _pct(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.0%}"


def render_markdown(runs: dict, out_dir: Path) -> None:
    lines = [
        "# FeedCode evaluation results",
        "",
        "Generated by `eval/run_eval.py`. Do not edit by hand.",
        "",
        "Recall counts failed reviews as misses. The false-positive rate is over the clean",
        "snippets that were actually reviewed.",
        "",
        "| Model | Run at (UTC) | Recall | Location recall | False-positive rate (clean) "
        "| Failed | Avg latency | p95 latency |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for name, run_data in runs.items():
        s = run_data["summary"]
        lines.append(
            f"| `{name}` | {run_data['run_at']} | {s['issues_found']}/{s['seeded_issues']} "
            f"({s['recall']:.0%}) | {s['location_recall']:.0%} | "
            f"{_pct(s['false_positive_rate'])} of {s.get('clean_cases_reviewed')} "
            f"| {s['failed_reviews']} | "
            f"{s['avg_latency_ms']} ms | {s['p95_latency_ms']} ms |"
        )
    for name, run_data in runs.items():
        lines += ["", f"## `{name}` per case", "", "| Case | Found | Findings | Latency | Missed |"]
        lines.append("|---|---|---|---|---|")
        for c in run_data["cases"]:
            missed = "; ".join(c["missed"]) or ("(clean)" if c["expected"] == 0 else "")
            if c["status"] != "completed":
                missed = f"review failed: {(c.get('error') or '')[:80]}"
            if c["expected"] == 0 and c["false_positive_findings"]:
                missed = f"{c['false_positive_findings']} false positive(s)"
            lines.append(
                f"| {c['id']} | {c['found']}/{c['expected']} | {c['findings']} | "
                f"{c['latency_ms']} ms | {missed} |"
            )
    (out_dir / "results.md").write_text("\n".join(lines) + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--provider", choices=["fake", "gemini"])
    parser.add_argument("--model", help="Gemini model name (default from settings)")
    parser.add_argument("--delay", type=float, default=None, help="seconds between cases")
    parser.add_argument("--only", nargs="*", help="case ids to run")
    parser.add_argument("--out", type=Path, default=ROOT)
    args = parser.parse_args(argv)

    overrides = {}
    if args.provider:
        overrides["llm_provider"] = args.provider
    if args.model:
        overrides["gemini_model"] = args.model
    settings = Settings(**overrides)
    agent = ReviewAgent(build_llm(settings), chunk_max_lines=settings.chunk_max_lines)
    delay = (
        args.delay if args.delay is not None else (7.0 if settings.llm_provider == "gemini" else 0)
    )

    cases = load_cases()
    if args.only:
        cases = [c for c in cases if c.id in set(args.only)]
    print(f"Evaluating {agent.model_name} on {len(cases)} cases...", file=sys.stderr)
    results = run(agent, cases, delay=delay)
    summary = summarize(results, cases)
    if not args.only:  # partial runs are for debugging; don't record them
        write_outputs(agent.model_name, summary, results, args.out)
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
