from pydantic import BaseModel

from app.models.enums import Category, Severity


class CategoryCount(BaseModel):
    category: Category
    count: int


class StatsOut(BaseModel):
    total_reviews: int
    total_comments: int
    by_severity: dict[Severity, int]
    by_category: dict[Category, int]
    top_categories: list[CategoryCount]
