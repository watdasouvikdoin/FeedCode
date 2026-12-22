"""The GitHub Action script (.github/actions/feedcode-review/review.py), with GitHub and the
FeedCode API faked: no network calls."""

import importlib.util
import json
from pathlib import Path

import pytest

from app.agent.diff_parser import parse_unified_diff

SCRIPT = Path(__file__).parents[2] / ".github/actions/feedcode-review/review.py"
_spec = importlib.util.spec_from_file_location("feedcode_review_action", SCRIPT)
action = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(action)

DIFF = """\
diff --git a/app/orders.py b/app/orders.py
index 1111111..2222222 100644
--- a/app/orders.py
+++ b/app/orders.py
@@ -10,4 +10,6 @@ def total(items):
     subtotal = 0
-    for i in range(len(items)):
+    for i in range(1, len(items)):
         subtotal += items[i].price
+    if subtotal > 100:
+        subtotal *= 0.9
     return subtotal
diff --git a/README.md b/README.md
new file mode 100644
--- /dev/null
+++ b/README.md
@@ -0,0 +1,2 @@
+# Orders
+Small shop.
\\ No newline at end of file
diff --git a/old.py b/old.py
deleted file mode 100644
--- a/old.py
+++ /dev/null
@@ -1,2 +0,0 @@
-x = 1
-y = 2
"""


def comment(path="app/orders.py", start=11, end=11, severity="major", **extra):
    return {
        "file_path": path,
        "line_start": start,
        "line_end": end,
        "severity": severity,
        "category": "bug",
        "message": "Off by one: the first item is skipped.",
        "suggestion": "for i in range(len(items)):",
        **extra,
    }


def review(comments, **extra):
    return {
        "id": 7,
        "status": "completed",
        "summary": "Found 1 issue.",
        "model_name": "fake",
        "latency_ms": 1200,
        "comment_count": len(comments),
        "comments": comments,
        **extra,
    }


# --- Diff ---------------------------------------------------------------------------------


def test_commentable_lines_are_new_side_lines_in_hunks():
    lines = action.commentable_lines(DIFF)
    assert lines == {"app/orders.py": {10, 11, 12, 13, 14, 15}, "README.md": {1, 2}}


def test_matches_feedcodes_own_diff_parser():
    """Every line FeedCode can comment on must be a line GitHub accepts, or reviews break."""
    lines = action.commentable_lines(DIFF)
    for code_file in parse_unified_diff(DIFF):
        numbered = {line.number for line in code_file.lines if line.number is not None}
        assert numbered == lines[code_file.path]


# --- Placing comments ---------------------------------------------------------------------


def test_single_and_multi_line_comments_are_placed_on_the_diff():
    lines = action.commentable_lines(DIFF)
    single = action.anchor(comment(start=11, end=11), lines)
    assert single["path"] == "app/orders.py" and single["line"] == 11 and single["side"] == "RIGHT"
    assert "start_line" not in single

    multi = action.anchor(comment(start=13, end=14), lines)
    assert (multi["start_line"], multi["line"]) == (13, 14)


def test_partly_outside_falls_back_to_one_line_and_outside_is_none():
    lines = action.commentable_lines(DIFF)
    assert action.anchor(comment(start=14, end=40), lines)["line"] == 14
    assert action.anchor(comment(start=2, end=15), lines)["line"] == 15
    assert action.anchor(comment(start=40, end=41), lines) is None
    assert action.anchor(comment(path="old.py", start=1, end=1), lines) is None
    assert action.anchor(comment(path=None, start=11, end=11), lines) is None


def test_comment_body_shows_severity_message_and_fix():
    body = action.comment_body(comment(severity="critical"))
    assert body.startswith("**Critical** · bug")
    assert "Off by one" in body and "for i in range(len(items)):" in body
    multi_line_fix = action.comment_body(comment(suggestion="a = 1\nb = 2"))
    assert "```\na = 1\nb = 2\n```" in multi_line_fix
    assert "Suggested fix" not in action.comment_body(comment(suggestion=None))


def test_build_review_splits_inline_and_leftover_comments():
    body = action.build_review(
        review([comment(start=11, end=11), comment(start=40, end=42, severity="minor")]),
        DIFF,
        "abc123",
    )
    assert body["commit_id"] == "abc123" and body["event"] == "COMMENT"
    assert [c["line"] for c in body["comments"]] == [11]
    assert "Comments on lines outside this diff" in body["body"]
    assert "`app/orders.py:40–42`" in body["body"]
    assert "| 0 | 1 | 1 | 0 |" in body["body"]
    assert "review #7" in body["body"] and "1.2 s" in body["body"]
    assert body["body"].startswith(action.MARKER)


def test_failed_review_reports_the_reason():
    body = action.build_review(
        review([], status="failed", error_message="model unavailable"), DIFF, "abc"
    )
    assert body["comments"] == []
    assert "could not be completed: model unavailable" in body["body"]


def test_should_fail_thresholds():
    found = review([comment(severity="major")])
    assert not action.should_fail(found, "none")
    assert not action.should_fail(found, "critical")
    assert action.should_fail(found, "major")
    assert action.should_fail(found, "MINOR")
    assert not action.should_fail(review([]), "info")
    with pytest.raises(action.ActionError):
        action.should_fail(found, "blocker")


# --- Talking to FeedCode ------------------------------------------------------------------


class FakeHTTP:
    """Replays queued (status, body, headers) answers and records each request."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.calls = []

    def __call__(self, method, url, token, body=None, accept="application/json", timeout=30):
        self.calls.append({"method": method, "url": url, "token": token, "body": body})
        status, payload, headers = self.answers.pop(0)
        raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        return status, raw, headers


def error(message):
    return {"error": {"code": "x", "message": message, "details": None}}


def test_review_succeeds_after_server_wakes_up(monkeypatch):
    fake = FakeHTTP((503, error("waking"), {}), (201, review([]), {}))
    monkeypatch.setattr(action, "request", fake)
    waits = []
    result = action.run_feedcode_review("https://fc.example/", "fc_x", DIFF, sleep=waits.append)
    assert result["id"] == 7
    assert waits == [15]
    assert fake.calls[0]["url"] == "https://fc.example/api/v1/reviews"
    assert fake.calls[0]["body"] == {"diff": DIFF}


def test_rate_limit_waits_for_retry_after(monkeypatch):
    fake = FakeHTTP((429, error("slow down"), {"Retry-After": "42"}), (201, review([]), {}))
    monkeypatch.setattr(action, "request", fake)
    waits = []
    action.run_feedcode_review("https://fc.example", "fc_x", DIFF, sleep=waits.append)
    assert waits == [42]


def test_bad_token_fails_and_too_large_is_skipped(monkeypatch):
    monkeypatch.setattr(action, "request", FakeHTTP((401, error("Invalid"), {})))
    with pytest.raises(action.ActionError, match="FEEDCODE_TOKEN"):
        action.run_feedcode_review("https://fc.example", "fc_x", DIFF)

    monkeypatch.setattr(action, "request", FakeHTTP((413, error("Input has 812 lines"), {})))
    with pytest.raises(action.SkipReviewError, match="812 lines"):
        action.run_feedcode_review("https://fc.example", "fc_x", DIFF)


def test_gives_up_after_repeated_failures(monkeypatch):
    monkeypatch.setattr(action, "request", FakeHTTP(*[(502, b"Bad Gateway", {})] * 4))
    with pytest.raises(action.ActionError, match="did not complete"):
        action.run_feedcode_review("https://fc.example", "fc_x", DIFF, sleep=lambda _: None)


def test_tokens_are_never_sent_over_plain_http():
    with pytest.raises(action.ActionError, match="non-HTTPS"):
        action.request("GET", "http://evil.example/api", "fc_secret")


# --- The whole run ------------------------------------------------------------------------


@pytest.fixture
def pr_env(monkeypatch, tmp_path):
    event = tmp_path / "event.json"
    event.write_text(json.dumps({"pull_request": {"number": 3, "head": {"sha": "abc123"}}}))
    for key, value in {
        "GITHUB_EVENT_PATH": str(event),
        "GITHUB_REPOSITORY": "me/demo",
        "GITHUB_API_URL": "https://api.github.com",
        "GITHUB_TOKEN": "ghs_x",
        "FEEDCODE_TOKEN": "fc_x",
        "FEEDCODE_URL": "https://fc.example",
        "FEEDCODE_FAIL_ON": "none",
    }.items():
        monkeypatch.setenv(key, value)
    return monkeypatch


def test_main_downloads_reviews_and_posts(pr_env):
    fake = FakeHTTP(
        (200, DIFF.encode(), {}),
        (201, review([comment(start=11, end=11)]), {}),
        (200, {"id": 1}, {}),
    )
    pr_env.setattr(action, "request", fake)
    assert action.main() == 0

    download, feedcode, post = fake.calls
    assert download["url"] == "https://api.github.com/repos/me/demo/pulls/3"
    assert download["token"] == "ghs_x"
    assert feedcode["token"] == "fc_x"
    assert post["url"] == "https://api.github.com/repos/me/demo/pulls/3/reviews"
    assert post["body"]["comments"][0]["line"] == 11


def test_main_falls_back_to_summary_when_github_rejects_a_line(pr_env):
    fake = FakeHTTP(
        (200, DIFF.encode(), {}),
        (201, review([comment(start=11, end=11)]), {}),
        (422, error("line must be part of the diff"), {}),
        (200, {"id": 1}, {}),
    )
    pr_env.setattr(action, "request", fake)
    assert action.main() == 0
    retry = fake.calls[3]["body"]
    assert retry["comments"] == [] and "app/orders.py:11" in retry["body"]


def test_main_fails_the_check_at_the_chosen_severity(pr_env):
    pr_env.setenv("FEEDCODE_FAIL_ON", "major")
    fake = FakeHTTP(
        (200, DIFF.encode(), {}),
        (201, review([comment(severity="critical")]), {}),
        (200, {"id": 1}, {}),
    )
    pr_env.setattr(action, "request", fake)
    assert action.main() == 1


def test_main_skips_without_token_or_changes(pr_env):
    pr_env.setenv("FEEDCODE_TOKEN", "")  # e.g. a pull request from a fork
    assert action.main() == 0

    pr_env.setenv("FEEDCODE_TOKEN", "fc_x")
    pr_env.setattr(action, "request", FakeHTTP((200, b"", {})))
    assert action.main() == 0
