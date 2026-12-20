from sqlalchemy.orm import Session

from app.models import Category, ReviewComment, Severity, User
from app.repositories.reviews import ReviewRepository
from app.schemas.stats import CategoryCount, StatsOut

TOP_N = 3


class StatsService:
    def __init__(self, db: Session):
        self.reviews = ReviewRepository(db)

    def for_user(self, user: User) -> StatsOut:
        severity_counts = self.reviews.count_comments_by(user.id, ReviewComment.severity)
        category_counts = self.reviews.count_comments_by(user.id, ReviewComment.category)
        by_severity = {s: severity_counts.get(s.value, 0) for s in Severity}
        by_category = {c: category_counts.get(c.value, 0) for c in Category}
        top = sorted(
            (item for item in by_category.items() if item[1] > 0),
            key=lambda item: (-item[1], item[0].value),
        )[:TOP_N]
        return StatsOut(
            total_reviews=self.reviews.count_reviews(user.id),
            total_comments=sum(by_severity.values()),
            by_severity=by_severity,
            by_category=by_category,
            top_categories=[CategoryCount(category=c, count=n) for c, n in top],
        )
