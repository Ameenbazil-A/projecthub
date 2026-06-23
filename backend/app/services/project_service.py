from sqlalchemy.orm import Session, joinedload
from fastapi import HTTPException, status
from app.models.models import Project, User, UserRole
from app.schemas.schemas import ProjectCreate, ProjectUpdate, PaginatedProjects
import math


def create_project(db: Session, data: ProjectCreate, current_user: User) -> Project:
    project = Project(
        name=data.name,
        description=data.description,
        created_by=current_user.id,
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


def get_project(db: Session, project_id: int) -> Project:
    project = (
        db.query(Project)
        .options(joinedload(Project.creator))
        .filter(Project.id == project_id)
        .first()
    )
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found",
        )
    return project


def list_projects(
    db: Session, page: int = 1, page_size: int = 20
) -> PaginatedProjects:
    offset = (page - 1) * page_size
    total = db.query(Project).count()
    projects = (
        db.query(Project)
        .options(joinedload(Project.creator))
        .offset(offset)
        .limit(page_size)
        .all()
    )
    return PaginatedProjects(
        total=total,
        page=page,
        page_size=page_size,
        pages=math.ceil(total / page_size) if total > 0 else 1,
        items=projects,
    )


def update_project(
    db: Session, project_id: int, data: ProjectUpdate, current_user: User
) -> Project:
    project = get_project(db, project_id)

    # Only creator or admin can update
    if project.created_by != current_user.id and current_user.role != UserRole.admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this project",
        )

    for field, value in data.model_dump(exclude_none=True).items():
        setattr(project, field, value)

    db.commit()
    db.refresh(project)
    return project


def delete_project(
    db: Session, project_id: int, current_user: User
) -> None:
    project = get_project(db, project_id)

    if project.created_by != current_user.id and current_user.role != UserRole.admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this project",
        )

    db.delete(project)
    db.commit()
