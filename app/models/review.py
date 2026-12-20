from sqlalchemy import Enum, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import Category, ReviewStatus, Severity, SourceType


def _enum(enum_cls: type, name: str) -> Enum:
    # Stored as VARCHAR + CHECK constraint (not a native PG enum): portable across SQLite and
    # Postgres, and adding a value later is a simple migration.
    return Enum(
        enum_cls,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=20,
        values_callable=lambda e: [m.value for m in e],
    )


class Review(TimestampMixin, Base):
    __tablename__ = "reviews"
    __table_args__ = (Index("ix_reviews_user_id_created_at", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    # Deleting a project keeps its reviews (history and stats) but unassigns them.
    project_id: Mapped[int | None] = mapped_column(
        ForeignKey("projects.id", ondelete="SET NULL"), index=True, nullable=True
    )
    source_type: Mapped[SourceType] = mapped_column(_enum(SourceType, "source_type"))
    language: Mapped[str | None] = mapped_column(String(32))
    filename: Mapped[str | None] = mapped_column(String(255))
    source_url: Mapped[str | None] = mapped_column(String(500))
    input_text: Mapped[str] = mapped_column(Text, nullable=False)
    input_truncated: Mapped[bool] = mapped_column(default=False, nullable=False)
    status: Mapped[ReviewStatus] = mapped_column(
        _enum(ReviewStatus, "review_status"), default=ReviewStatus.PENDING, nullable=False
    )
    summary: Mapped[str | None] = mapped_column(Text)
    error_message: Mapped[str | None] = mapped_column(Text)
    model_name: Mapped[str | None] = mapped_column(String(64))
    latency_ms: Mapped[int | None] = mapped_column(Integer)

    comments: Mapped[list["ReviewComment"]] = relationship(
        back_populates="review",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="ReviewComment.id",
        lazy="selectin",
    )

    @property
    def comment_count(self) -> int:
        return len(self.comments)

    @property
    def worst_severity(self) -> Severity | None:
        """The most severe finding, so lists can show it without loading every comment."""
        return min((c.severity for c in self.comments), key=lambda s: s.rank, default=None)


class ReviewComment(Base):
    __tablename__ = "review_comments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    review_id: Mapped[int] = mapped_column(
        ForeignKey("reviews.id", ondelete="CASCADE"), index=True, nullable=False
    )
    file_path: Mapped[str | None] = mapped_column(String(500))
    line_start: Mapped[int] = mapped_column(Integer, nullable=False)
    line_end: Mapped[int] = mapped_column(Integer, nullable=False)
    severity: Mapped[Severity] = mapped_column(_enum(Severity, "severity"), index=True)
    category: Mapped[Category] = mapped_column(_enum(Category, "category"), index=True)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    suggestion: Mapped[str | None] = mapped_column(Text)

    review: Mapped[Review] = relationship(back_populates="comments")
