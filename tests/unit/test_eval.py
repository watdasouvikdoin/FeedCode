"""Keeps the evaluation dataset and scorer honest (runs offline with the fake LLM)."""

from app.agent.fake import FakeReviewLLM
from app.agent.graph import ReviewAgent
from app.agent.types import Finding
from eval.run_eval import load_cases, run, score_case, summarize


def test_dataset_anchors_resolve_and_shape():
    cases = load_cases()
    assert len(cases) >= 20
    assert sum(1 for c in cases if c.is_clean) >= 3
    assert {c.language for c in cases} == {"python", "javascript", "java"}
    for case in cases:
        for expected in case.expected:
            assert 1 <= expected.line <= len(case.code.splitlines())


def test_scoring_rules():
    case = next(c for c in load_cases() if c.id == "py_sql_injection")
    line = case.expected[0].line

    def f(line_start, category, severity="major"):
        return Finding(
            line_start=line_start,
            line_end=line_start,
            severity=severity,
            category=category,
            message="x",
        )

    assert score_case(case, "completed", [f(line + 1, "security")], 1).found == 1
    wrong_label = score_case(case, "completed", [f(line, "style")], 1)
    assert (wrong_label.found, wrong_label.found_location_only) == (0, 1)
    assert score_case(case, "completed", [f(line + 3, "security")], 1).found == 0


def test_full_run_with_fake_llm():
    cases = load_cases()
    results = run(ReviewAgent(FakeReviewLLM()), cases, verbose=False)
    summary = summarize(results, cases)
    assert summary["cases"] == len(cases)
    assert summary["failed_reviews"] == 0
    assert 0 <= summary["recall"] <= 1
