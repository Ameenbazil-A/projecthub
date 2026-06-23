from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from app.db.base import get_db
from app.schemas.schemas import ProjectCreate, ProjectUpdate, ProjectOut, PaginatedProjects
from app.services import project_service
from app.core.deps import get_current_user
from app.models.models import User

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.post(
    "/",
    response_model=ProjectOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create project",
)
def create_project(
    data: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return project_service.create_project(db, data, current_user)


@router.get("/", response_model=PaginatedProjects, summary="List projects")
def list_projects(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return project_service.list_projects(db, page, page_size)


@router.get("/{project_id}", response_model=ProjectOut, summary="Get project by ID")
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return project_service.get_project(db, project_id)


@router.patch("/{project_id}", response_model=ProjectOut, summary="Update project")
def update_project(
    project_id: int,
    data: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return project_service.update_project(db, project_id, data, current_user)


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete project",
)
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project_service.delete_project(db, project_id, current_user)
