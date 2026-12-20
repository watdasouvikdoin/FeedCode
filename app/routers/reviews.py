from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.agent.graph import ReviewAgent
from app.core.config import Settings
from app.db.session import get_db
from app.models import Category, Review, Severity, SourceType, User
from app.repositories.reviews import ReviewFilters
from app.routers.deps import (
    enforce_review_rate_limit,
    get_current_user,
    get_github_client,
    get_review_agent,
    get_settings_dep,
)
from app.schemas.common import ERROR_RESPONSES, ErrorOut
from app.schemas.reviews import (
    GitHubPRReviewCreate,
    ReviewCreate,
    ReviewOut,
    ReviewPage,
    ReviewSummaryOut,
)
from app.services.github import GitHubClient, parse_pr_url
from app.services.reviews import ReviewService

router = APIRouter(prefix="/reviews", tags=["reviews"], responses=ERROR_RESPONSES)


def get_review_service(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
    agent: ReviewAgent = Depends(get_review_agent),
) -> ReviewService:
    return ReviewService(db, settings, agent)


CREATE_RESPONSES = {
    413: {"model": ErrorOut, "description": "Input over the size limit"},
    429: {"model": ErrorOut, "description": "Per-user rate limit hit"},
}


@router.post(
    "",
    response_model=ReviewOut,
    status_code=status.HTTP_201_CREATED,
    responses=CREATE_RESPONSES,
    dependencies=[Depends(enforce_review_rate_limit)],
    summary="Review a code snippet or a unified diff",
    description=(
        "Runs the review synchronously (typically a few seconds with Gemini). "
        "If the model fails twice the review is stored with `status: failed` and an "
        "`error_message`."
    ),
)
def create_review(
    body: ReviewCreate,
    user: User = Depends(get_current_user),
    service: ReviewService = Depends(get_review_service),
) -> Review:
    is_diff = body.diff is not None
    return service.create(
        user,
        body.diff if is_diff else body.code,  # type: ignore[arg-type]
        source_type=SourceType.DIFF if is_diff else SourceType.SNIPPET,
        language=body.language.lower() if body.language else None,
        filename=body.filename,
        project_id=body.project_id,
    )


@router.post(
    "/github-pr",
    response_model=ReviewOut,
    status_code=status.HTTP_201_CREATED,
    responses={**CREATE_RESPONSES, 502: {"model": ErrorOut, "description": "GitHub error"}},
    dependencies=[Depends(enforce_review_rate_limit)],
    summary="Review a public GitHub pull request by URL",
    description="Fetches the PR's unified diff from the GitHub API and reviews it like `diff`.",
)
def create_github_pr_review(
    body: GitHubPRReviewCreate,
    user: User = Depends(get_current_user),
    service: ReviewService = Depends(get_review_service),
    github: GitHubClient = Depends(get_github_client),
) -> Review:
    pr = parse_pr_url(body.pr_url)
    diff = github.fetch_diff(pr)
    return service.create(
        user,
        diff,
        source_type=SourceType.GITHUB_PR,
        filename=f"{pr.owner}/{pr.repo}#{pr.number}",
        project_id=body.project_id,
        source_url=pr.url,
    )


@router.get("", response_model=ReviewPage, summary="List your reviews, newest first")
def list_reviews(
    project_id: int | None = Query(default=None, ge=1),
    severity: Severity | None = Query(default=None, description="Has a comment of this severity"),
    category: Category | None = Query(default=None, description="Has a comment in this category"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(get_current_user),
    service: ReviewService = Depends(get_review_service),
) -> ReviewPage:
    filters = ReviewFilters(project_id=project_id, severity=severity, category=category)
    items, total = service.list(user, filters, limit, offset)
    return ReviewPage(
        items=[ReviewSummaryOut.model_validate(r) for r in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{review_id}", response_model=ReviewOut, summary="Get a review with its comments")
def get_review(
    review_id: int,
    user: User = Depends(get_current_user),
    service: ReviewService = Depends(get_review_service),
) -> Review:
    return service.get(user, review_id)


@router.delete("/{review_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a review")
def delete_review(
    review_id: int,
    user: User = Depends(get_current_user),
    service: ReviewService = Depends(get_review_service),
) -> Response:
    service.delete(user, review_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
