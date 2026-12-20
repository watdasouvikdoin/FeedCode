from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError
from app.models import Project, User
from app.repositories.projects import ProjectRepository


class ProjectService:
    def __init__(self, db: Session):
        self.db = db
        self.projects = ProjectRepository(db)

    def create(self, owner: User, name: str) -> Project:
        if self.projects.get_by_name(owner.id, name) is not None:
            raise ConflictError(f"You already have a project named '{name}'")
        project = Project(owner_id=owner.id, name=name)
        try:
            self.projects.add(project)
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictError(f"You already have a project named '{name}'") from exc
        return project

    def list(self, owner: User) -> list[Project]:
        return self.projects.list_for_owner(owner.id)

    def get(self, owner: User, project_id: int) -> Project:
        # Another user's project is reported as 404, not 403, so ids cannot be probed.
        project = self.projects.get_for_owner(project_id, owner.id)
        if project is None:
            raise NotFoundError("Project not found")
        return project

    def delete(self, owner: User, project_id: int) -> None:
        project = self.get(owner, project_id)
        self.projects.delete(project)
        self.db.commit()
