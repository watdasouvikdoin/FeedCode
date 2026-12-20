import httpx
import pytest

from app.core.errors import InvalidInputError, NotFoundError, UpstreamError
from app.services.github import GitHubClient, PullRequestRef, parse_pr_url


@pytest.mark.parametrize(
    "url",
    [
        "https://github.com/octocat/Hello-World/pull/1",
        "https://github.com/octocat/Hello-World/pull/1/",
        "https://github.com/octocat/Hello-World/pull/1/files",
        "  https://github.com/a-b/c.d_e/pull/42  ",
    ],
)
def test_parse_valid_urls(url):
    pr = parse_pr_url(url)
    assert pr.number in (1, 42)


@pytest.mark.parametrize(
    "url",
    [
        "http://github.com/o/r/pull/1",
        "https://github.com.evil.com/o/r/pull/1",
        "https://evil.com/github.com/o/r/pull/1",
        "https://github.com/o/r/issues/1",
        "https://github.com/o/../pull/1",
        "https://github.com/o/r/pull/abc",
    ],
)
def test_parse_rejects_other_urls(url):
    with pytest.raises(InvalidInputError):
        parse_pr_url(url)


def client_returning(status: int, text: str = "", seen: list | None = None) -> GitHubClient:
    def handler(request: httpx.Request) -> httpx.Response:
        if seen is not None:
            seen.append(request)
        return httpx.Response(status, text=text)

    return GitHubClient(token="t0ken", transport=httpx.MockTransport(handler))


def test_fetch_diff_requests_diff_media_type():
    seen: list = []
    diff = client_returning(200, "@@ -1 +1 @@\n+x\n", seen).fetch_diff(PullRequestRef("o", "r", 7))
    assert diff.startswith("@@")
    request = seen[0]
    assert request.url == "https://api.github.com/repos/o/r/pulls/7"
    assert request.headers["accept"] == "application/vnd.github.diff"
    assert request.headers["authorization"] == "Bearer t0ken"


@pytest.mark.parametrize(
    ("status", "error"),
    [
        (404, NotFoundError),
        (403, UpstreamError),
        (429, UpstreamError),
        (406, InvalidInputError),
        (500, UpstreamError),
    ],
)
def test_fetch_diff_errors(status, error):
    with pytest.raises(error):
        client_returning(status).fetch_diff(PullRequestRef("o", "r", 1))


def test_network_error_is_upstream_error():
    def handler(request):
        raise httpx.ConnectError("down")

    client = GitHubClient(transport=httpx.MockTransport(handler))
    with pytest.raises(UpstreamError):
        client.fetch_diff(PullRequestRef("o", "r", 1))
