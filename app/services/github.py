"""Fetch the unified diff of a public GitHub pull request."""

import re
from dataclasses import dataclass

import httpx

from app.core.errors import InvalidInputError, NotFoundError, UpstreamError

# Only well-formed github.com PR URLs are accepted, and only the parsed owner/repo/number are
# used to build the API URL, so user input can never point the server at another host (SSRF).
PR_URL_RE = re.compile(
    r"^https://github\.com/(?P<owner>[A-Za-z0-9-]{1,39})/(?P<repo>[A-Za-z0-9._-]{1,100})"
    r"/pull/(?P<number>\d{1,9})(?:/(?:files|commits)?)?/?$"
)


@dataclass(frozen=True)
class PullRequestRef:
    owner: str
    repo: str
    number: int

    @property
    def url(self) -> str:
        return f"https://github.com/{self.owner}/{self.repo}/pull/{self.number}"


def parse_pr_url(url: str) -> PullRequestRef:
    match = PR_URL_RE.match(url.strip())
    if not match or match["repo"] in (".", ".."):
        raise InvalidInputError(
            "Expected a pull request URL like https://github.com/owner/repo/pull/123"
        )
    return PullRequestRef(match["owner"], match["repo"], int(match["number"]))


class GitHubClient:
    def __init__(
        self,
        api_url: str = "https://api.github.com",
        token: str | None = None,
        transport: httpx.BaseTransport | None = None,
        timeout: float = 20.0,
    ):
        headers = {
            "Accept": "application/vnd.github.diff",
            "User-Agent": "feedcode",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        self._client = httpx.Client(
            base_url=api_url, headers=headers, timeout=timeout, transport=transport
        )

    def fetch_diff(self, pr: PullRequestRef) -> str:
        try:
            response = self._client.get(f"/repos/{pr.owner}/{pr.repo}/pulls/{pr.number}")
        except httpx.HTTPError as exc:
            raise UpstreamError("Could not reach GitHub") from exc
        if response.status_code == 404:
            raise NotFoundError("Pull request not found (only public repositories are supported)")
        if response.status_code in (403, 429):
            raise UpstreamError("GitHub rate limit reached; try again later")
        if response.status_code == 406:  # GitHub refuses diffs that are too large
            raise InvalidInputError("This pull request's diff is too large to review")
        if response.status_code != 200:
            raise UpstreamError(f"GitHub returned HTTP {response.status_code}")
        return response.text
