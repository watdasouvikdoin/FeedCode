import logging
import time

from sqlalchemy.orm import Session

from app.agent.diff_parser import DiffParseError
from app.agent.graph import ReviewAgent
from app.agent.types import AgentInput
from app.core.config import Settings
from app.core.errors import InvalidInputError, NotFoundError
from app.guardrails.input import validate_review_input
from app.models import Review, ReviewComment, ReviewStatus, SourceType, User
from app.repositories.projects import ProjectRepository
from app.repositories.reviews import ReviewFilters, ReviewRepository

logger = logging.getLogger(__name__)


class ReviewService:
    def __init__(self, db: Session, settings: Settings, agent: ReviewAgent):
        self.db = db
        self.settings = settings
        self.agent = agent
        self.reviews = ReviewRepository(db)
        self.projects = ProjectRepository(db)

    def create(
        self,
        user: User,
        text: str,
        *,
        source_type: SourceType,
        language: str | None = None,
        filename: str | None = None,
        project_id: int | None = None,
        source_url: str | None = None,
    ) -> Review:
        is_diff = source_type in (SourceType.DIFF, SourceType.GITHUB_PR)
        validate_review_input(text, is_diff=is_diff, settings=self.settings)
        if project_id is not None and self.projects.get_for_owner(project_id, user.id) is None:
            raise NotFoundError("Project not found")

        limit = self.settings.stored_input_max_chars
        review = Review(
            user_id=user.id,
            project_id=project_id,
            source_type=source_type,
            language=language,
            filename=filename,
            source_url=source_url,
            input_text=text[:limit],
            input_truncated=len(text) > limit,
            status=ReviewStatus.PENDING,
            model_name=self.agent.model_name,
        )
        self.reviews.add(review)
        self.db.commit()  # a crash during the LLM call leaves a visible 'pending' row

        started = time.perf_counter()
        try:
            result = self.agent.run(
                AgentInput(text=text, is_diff=is_diff, language=language, filename=filename)
            )
        except DiffParseError as exc:
            self.reviews.delete(review)
            self.db.commit()
            raise InvalidInputError(str(exc)) from exc
        review.latency_ms = int((time.perf_counter() - started) * 1000)
        review.language = result.language
        review.status = result.status

        if result.status == ReviewStatus.COMPLETED:
            review.summary = result.summary
            review.comments = [
                ReviewComment(
                    file_path=f.file_path,
                    line_start=f.line_start,
                    line_end=f.line_end,
                    severity=f.severity,
                    category=f.category,
                    message=f.message,
                    suggestion=f.suggestion,
                )
                for f in result.findings
            ]
        else:
            review.error_message = result.error
        self.db.commit()
        logger.info(
            "review id=%s status=%s findings=%s dropped=%s llm_calls=%s latency_ms=%s",
            review.id,
            review.status,
            len(result.findings),
            result.dropped_findings,
            result.llm_calls,
            review.latency_ms,
        )
        return review

    def get(self, user: User, review_id: int) -> Review:
        review = self.reviews.get_for_user(review_id, user.id)
        if review is None:
            raise NotFoundError("Review not found")
        return review

    def list(
        self, user: User, filters: ReviewFilters, limit: int, offset: int
    ) -> tuple[list[Review], int]:
        return self.reviews.list_for_user(user.id, filters, limit, offset)

    def delete(self, user: User, review_id: int) -> None:
        self.reviews.delete(self.get(user, review_id))
        self.db.commit()
