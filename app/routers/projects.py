from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Project, User
from app.routers.deps import get_current_user
from app.schemas.common import ERROR_RESPONSES, ErrorOut
from app.schemas.projects import ProjectIn, ProjectOut
from app.services.projects import ProjectService

router = APIRouter(prefix="/projects", tags=["projects"], responses=ERROR_RESPONSES)


def get_project_service(db: Session = Depends(get_db)) -> ProjectService:
    return ProjectService(db)


@router.post(
    "",
    response_model=ProjectOut,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"model": ErrorOut}},
    summary="Create a project to group reviews",
)
def create_project(
    body: ProjectIn,
    user: User = Depends(get_current_user),
    service: ProjectService = Depends(get_project_service),
) -> Project:
    return service.create(user, body.name)


@router.get("", response_model=list[ProjectOut], summary="List your projects")
def list_projects(
    user: User = Depends(get_current_user),
    service: ProjectService = Depends(get_project_service),
) -> list[Project]:
    return service.list(user)


@router.get("/{project_id}", response_model=ProjectOut, summary="Get one of your projects")
def get_project(
    project_id: int,
    user: User = Depends(get_current_user),
    service: ProjectService = Depends(get_project_service),
) -> Project:
    return service.get(user, project_id)


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a project (its reviews are kept, unassigned)",
)
def delete_project(
    project_id: int,
    user: User = Depends(get_current_user),
    service: ProjectService = Depends(get_project_service),
) -> Response:
    service.delete(user, project_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
