from dataclasses import dataclass

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models import Category, Review, ReviewComment, Severity


@dataclass(frozen=True)
class ReviewFilters:
    project_id: int | None = None
    severity: Severity | None = None
    category: Category | None = None


class ReviewRepository:
    def __init__(self, db: Session):
        self.db = db

    def add(self, review: Review) -> Review:
        self.db.add(review)
        self.db.flush()
        return review

    def get_for_user(self, review_id: int, user_id: int) -> Review | None:
        return self.db.scalar(
            select(Review).where(Review.id == review_id, Review.user_id == user_id)
        )

    def _filtered(self, stmt: Select, user_id: int, filters: ReviewFilters) -> Select:
        stmt = stmt.where(Review.user_id == user_id)
        if filters.project_id is not None:
            stmt = stmt.where(Review.project_id == filters.project_id)
        if filters.severity is not None or filters.category is not None:
            matching = select(ReviewComment.review_id)
            if filters.severity is not None:
                matching = matching.where(ReviewComment.severity == filters.severity)
            if filters.category is not None:
                matching = matching.where(ReviewComment.category == filters.category)
            stmt = stmt.where(Review.id.in_(matching))
        return stmt

    def list_for_user(
        self, user_id: int, filters: ReviewFilters, limit: int, offset: int
    ) -> tuple[list[Review], int]:
        total = self.db.scalar(self._filtered(select(func.count(Review.id)), user_id, filters))
        stmt = (
            self._filtered(select(Review), user_id, filters)
            .order_by(Review.created_at.desc(), Review.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt)), int(total or 0)

    def delete(self, review: Review) -> None:
        self.db.delete(review)
        self.db.flush()

    # --- aggregates for /stats -------------------------------------------------------------

    def count_reviews(self, user_id: int) -> int:
        return int(
            self.db.scalar(select(func.count(Review.id)).where(Review.user_id == user_id)) or 0
        )

    def count_comments_by(self, user_id: int, column) -> dict[str, int]:
        stmt = (
            select(column, func.count(ReviewComment.id))
            .join(Review, Review.id == ReviewComment.review_id)
            .where(Review.user_id == user_id)
            .group_by(column)
        )
        return {str(value): int(count) for value, count in self.db.execute(stmt)}
