"""FeedCode pull request reviewer for GitHub Actions.

Runs on a pull_request event:
1. downloads the PR's diff from GitHub,
2. sends it to the FeedCode API (POST /api/v1/reviews),
3. posts one GitHub review: a summary plus a comment on each line FeedCode flagged.

GitHub only accepts review comments on lines that appear in the diff (added lines and their
context). Comments on other lines are listed in the summary instead, so the review is never
rejected. Standard library only, so the action needs no install step.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

SEVERITY_ORDER = ["info", "minor", "major", "critical"]
SEVERITY_LABEL = {"critical": "Critical", "major": "Major", "minor": "Minor", "info": "Info"}
HUNK_HEADER = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")
MARKER = "<!-- feedcode-review -->"


class ActionError(Exception):
    """A problem that fails the check; the message is shown in the job log."""


class SkipReviewError(Exception):
    """FeedCode can't review this pull request (too large, not code); warn but don't fail."""


# --- Diff ---------------------------------------------------------------------------------


def commentable_lines(diff: str) -> dict[str, set[int]]:
    """Map each file to the new-file line numbers GitHub lets us comment on.

    Those are the added ("+") and unchanged context (" ") lines inside each hunk. Deleted files
    have no new side, so they get no entry.
    """
    lines: dict[str, set[int]] = {}
    path: str | None = None
    new_line = 0
    in_hunk = False
    for raw in diff.splitlines():
        if raw.startswith("diff --git "):
            path, in_hunk = None, False
        elif raw.startswith("+++ "):
            target = raw[4:].strip()
            path = None if target == "/dev/null" else target.removeprefix("b/")
            if path is not None:
                lines.setdefault(path, set())
            in_hunk = False
        elif (match := HUNK_HEADER.match(raw)) and path is not None:
            new_line, in_hunk = int(match.group(1)), True
        elif in_hunk and path is not None:
            if raw.startswith(("+", " ")) or raw == "":  # added or unchanged context line
                lines[path].add(new_line)
                new_line += 1
            elif raw.startswith("-") or raw.startswith("\\"):
                continue  # old-side line, or "\ No newline at end of file"
            else:
                in_hunk = False
    return lines


# --- Building the GitHub review -----------------------------------------------------------


def comment_body(comment: dict[str, Any]) -> str:
    label = SEVERITY_LABEL.get(comment["severity"], comment["severity"])
    parts = [f"**{label}** · {comment['category']}", "", comment["message"].strip()]
    suggestion = (comment.get("suggestion") or "").strip()
    if suggestion:
        parts += ["", "**Suggested fix**"]
        parts += ["```", suggestion, "```"] if "\n" in suggestion else [suggestion]
    return "\n".join(parts)


def anchor(comment: dict[str, Any], lines: dict[str, set[int]]) -> dict[str, Any] | None:
    """Place a FeedCode comment on the diff, or return None if none of its lines are in it."""
    path = comment.get("file_path")
    allowed = lines.get(path or "")
    if not allowed:
        return None
    start, end = comment["line_start"], comment["line_end"]
    placed: dict[str, Any] = {"path": path, "side": "RIGHT", "body": comment_body(comment)}
    if start < end and all(n in allowed for n in range(start, end + 1)):
        placed.update(start_line=start, start_side="RIGHT", line=end)
    elif end in allowed:
        placed["line"] = end
    elif start in allowed:
        placed["line"] = start
    else:
        return None
    return placed


def summary_body(review: dict[str, Any], leftovers: list[dict[str, Any]]) -> str:
    counts = {s: 0 for s in SEVERITY_ORDER}
    for c in review.get("comments", []):
        counts[c["severity"]] = counts.get(c["severity"], 0) + 1
    out = [MARKER, "### FeedCode review", ""]
    if review.get("status") == "failed":
        reason = review.get("error_message") or "unknown error"
        out.append(f"The review could not be completed: {reason}")
        return "\n".join(out)
    out.append(review.get("summary") or "No summary.")
    if review.get("comments"):
        out += [
            "",
            "| Critical | Major | Minor | Info |",
            "|---|---|---|---|",
            "| {critical} | {major} | {minor} | {info} |".format(**counts),
        ]
    if leftovers:
        out += ["", "<details><summary>Comments on lines outside this diff</summary>", ""]
        for c in leftovers:
            where = f"{c.get('file_path') or 'input'}:{c['line_start']}"
            if c["line_end"] != c["line_start"]:
                where += f"–{c['line_end']}"
            label = SEVERITY_LABEL.get(c["severity"], c["severity"])
            out.append(f"- **{label}** · {c['category']} · `{where}`: {c['message'].strip()}")
        out += ["", "</details>"]
    meta = [m for m in (review.get("model_name"), _seconds(review.get("latency_ms"))) if m]
    if meta:
        out += ["", f"<sub>{' · '.join(meta)} · review #{review.get('id')}</sub>"]
    return "\n".join(out)


def _seconds(ms: int | None) -> str | None:
    return f"{ms / 1000:.1f} s" if ms else None


def build_review(review: dict[str, Any], diff: str, commit_id: str) -> dict[str, Any]:
    """The JSON body for POST /repos/{owner}/{repo}/pulls/{number}/reviews."""
    lines = commentable_lines(diff)
    inline, leftovers = [], []
    for c in review.get("comments", []):
        placed = anchor(c, lines)
        (inline if placed else leftovers).append(placed or c)
    return {
        "commit_id": commit_id,
        "event": "COMMENT",
        "body": summary_body(review, leftovers),
        "comments": inline,
    }


def should_fail(review: dict[str, Any], fail_on: str) -> bool:
    fail_on = fail_on.strip().lower()
    if fail_on in ("", "none"):
        return False
    if fail_on not in SEVERITY_ORDER:
        raise ActionError(f"fail-on must be none, info, minor, major or critical, not '{fail_on}'")
    threshold = SEVERITY_ORDER.index(fail_on)
    return any(SEVERITY_ORDER.index(c["severity"]) >= threshold for c in review.get("comments", []))


# --- HTTP ---------------------------------------------------------------------------------


def request(
    method: str,
    url: str,
    token: str,
    body: dict | None = None,
    accept: str = "application/json",
    timeout: float = 30,
) -> tuple[int, bytes, dict[str, str]]:
    if not url.startswith(("https://", "http://localhost", "http://127.0.0.1")):
        # The token travels in a header, so never send it over plain HTTP to another host.
        raise ActionError(f"Refusing to send a token to a non-HTTPS URL: {url}")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)  # noqa: S310 (scheme checked)
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", accept)
    req.add_header("User-Agent", "feedcode-review-action")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (scheme checked)
            return resp.status, resp.read(), dict(resp.headers)
    except urllib.error.HTTPError as err:
        return err.code, err.read(), dict(err.headers or {})


def error_message(raw: bytes) -> str:
    try:
        return json.loads(raw)["error"]["message"]
    except (ValueError, KeyError, TypeError):
        return raw.decode(errors="replace")[:300]


def run_feedcode_review(base_url: str, token: str, diff: str, sleep=time.sleep) -> dict[str, Any]:
    """POST the diff to FeedCode. Retries while a sleeping free-tier server wakes up."""
    url = base_url.rstrip("/") + "/api/v1/reviews"
    last_problem = ""
    for attempt in range(4):
        try:
            status, raw, headers = request("POST", url, token, {"diff": diff}, timeout=180)
        except (urllib.error.URLError, TimeoutError) as exc:
            status, raw, headers, last_problem = 0, b"", {}, f"could not reach FeedCode ({exc})"
        if status == 201:
            return json.loads(raw)
        if status == 401:
            raise ActionError("FeedCode rejected the token. Check the FEEDCODE_TOKEN secret.")
        if status in (413, 422):
            raise SkipReviewError(f"FeedCode can't review this diff: {error_message(raw)}")
        if status == 429:
            wait = int(headers.get("Retry-After", "30"))
            last_problem = f"rate limited, waiting {wait} s"
        elif status:
            wait = 15 * (attempt + 1)
            last_problem = f"FeedCode answered {status}: {error_message(raw)}"
        else:
            wait = 15 * (attempt + 1)
        print(f"Attempt {attempt + 1} failed ({last_problem}); retrying in {wait} s")
        sleep(wait)
    raise ActionError(f"FeedCode did not complete the review: {last_problem}")


# --- Entry point --------------------------------------------------------------------------


def main() -> int:
    env = os.environ
    feedcode_token = env.get("FEEDCODE_TOKEN", "").strip()
    if not feedcode_token:
        # Pull requests from forks don't get repository secrets, so this is expected there.
        print("::notice::No FeedCode token available (is FEEDCODE_TOKEN set?); skipping review.")
        return 0

    event = json.loads(Path(env["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    pr = event.get("pull_request")
    if not pr:
        print("::notice::Not a pull_request event; nothing to review.")
        return 0

    api = env.get("GITHUB_API_URL", "https://api.github.com")
    repo, number = env["GITHUB_REPOSITORY"], pr["number"]
    gh_token = env["GITHUB_TOKEN"]

    status, raw, _ = request(
        "GET", f"{api}/repos/{repo}/pulls/{number}", gh_token, accept="application/vnd.github.diff"
    )
    if status != 200:
        raise ActionError(f"Could not download the diff from GitHub ({status})")
    diff = raw.decode("utf-8", errors="replace")
    if not diff.strip():
        print("::notice::The pull request has no changes to review.")
        return 0

    review = run_feedcode_review(env.get("FEEDCODE_URL", ""), feedcode_token, diff)
    body = build_review(review, diff, pr["head"]["sha"])
    print(
        f"FeedCode review #{review['id']}: {review.get('comment_count', 0)} comments, "
        f"{len(body['comments'])} on changed lines"
    )

    reviews_url = f"{api}/repos/{repo}/pulls/{number}/reviews"
    status, raw, _ = request("POST", reviews_url, gh_token, body)
    if status == 422 and body["comments"]:
        # GitHub refused a line placement; post everything in the summary instead.
        print(
            f"::warning::GitHub rejected the inline comments ({error_message(raw)}); "
            "posting them in the summary."
        )
        body = build_review({**review}, "", pr["head"]["sha"])
        status, raw, _ = request("POST", reviews_url, gh_token, body)
    if status not in (200, 201):
        raise ActionError(f"Could not post the review to GitHub ({status}): {error_message(raw)}")

    if should_fail(review, env.get("FEEDCODE_FAIL_ON", "none")):
        print(f"::error::FeedCode found issues at or above '{env['FEEDCODE_FAIL_ON']}'.")
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SkipReviewError as exc:
        print(f"::warning::{exc}")
        sys.exit(0)
    except ActionError as exc:
        print(f"::error::{exc}")
        sys.exit(1)
