from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Project


class ProjectRepository:
    def __init__(self, db: Session):
        self.db = db

    def add(self, project: Project) -> Project:
        self.db.add(project)
        self.db.flush()
        return project

    def get_for_owner(self, project_id: int, owner_id: int) -> Project | None:
        return self.db.scalar(
            select(Project).where(Project.id == project_id, Project.owner_id == owner_id)
        )

    def get_by_name(self, owner_id: int, name: str) -> Project | None:
        return self.db.scalar(
            select(Project).where(Project.owner_id == owner_id, Project.name == name)
        )

    def list_for_owner(self, owner_id: int) -> list[Project]:
        stmt = select(Project).where(Project.owner_id == owner_id).order_by(Project.id)
        return list(self.db.scalars(stmt))

    def delete(self, project: Project) -> None:
        self.db.delete(project)
        self.db.flush()
