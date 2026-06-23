from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_
from fastapi import HTTPException, status
from typing import Optional
from app.models.models import Task, User, Project, UserRole, TaskStatus
from app.schemas.schemas import TaskCreate, TaskUpdate, TaskAssign, TaskStatusUpdate, PaginatedTasks
import math


def _get_task_or_404(db: Session, task_id: int) -> Task:
    task = (
        db.query(Task)
        .options(joinedload(Task.assignee), joinedload(Task.project))
        .filter(Task.id == task_id)
        .first()
    )
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} not found",
        )
    return task


def _verify_project_exists(db: Session, project_id: int) -> Project:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found",
        )
    return project


def _verify_user_exists(db: Session, user_id: int) -> User:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {user_id} not found",
        )
    return user


def create_task(db: Session, data: TaskCreate, current_user: User) -> Task:
    _verify_project_exists(db, data.project_id)
    if data.assigned_to:
        _verify_user_exists(db, data.assigned_to)

    task = Task(**data.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return _get_task_or_404(db, task.id)


def get_task(db: Session, task_id: int) -> Task:
    return _get_task_or_404(db, task_id)


def list_tasks(
    db: Session,
    page: int = 1,
    page_size: int = 20,
    project_id: Optional[int] = None,
    status: Optional[TaskStatus] = None,
    assigned_to: Optional[int] = None,
) -> PaginatedTasks:
    query = db.query(Task).options(
        joinedload(Task.assignee), joinedload(Task.project)
    )

    filters = []
    if project_id is not None:
        filters.append(Task.project_id == project_id)
    if status is not None:
        filters.append(Task.status == status)
    if assigned_to is not None:
        filters.append(Task.assigned_to == assigned_to)

    if filters:
        query = query.filter(and_(*filters))

    total = query.count()
    offset = (page - 1) * page_size
    tasks = query.offset(offset).limit(page_size).all()

    return PaginatedTasks(
        total=total,
        page=page,
        page_size=page_size,
        pages=math.ceil(total / page_size) if total > 0 else 1,
        items=tasks,
    )


def update_task(
    db: Session, task_id: int, data: TaskUpdate, current_user: User
) -> Task:
    task = _get_task_or_404(db, task_id)

    if data.assigned_to is not None:
        _verify_user_exists(db, data.assigned_to)

    for field, value in data.model_dump(exclude_none=True).items():
        setattr(task, field, value)

    db.commit()
    db.refresh(task)
    return _get_task_or_404(db, task_id)


def assign_task(
    db: Session, task_id: int, data: TaskAssign, current_user: User
) -> Task:
    task = _get_task_or_404(db, task_id)
    _verify_user_exists(db, data.assigned_to)

    task.assigned_to = data.assigned_to
    db.commit()
    db.refresh(task)
    return _get_task_or_404(db, task_id)


def update_task_status(
    db: Session, task_id: int, data: TaskStatusUpdate, current_user: User
) -> Task:
    task = _get_task_or_404(db, task_id)
    task.status = data.status
    db.commit()
    db.refresh(task)
    return _get_task_or_404(db, task_id)


def delete_task(db: Session, task_id: int, current_user: User) -> None:
    task = _get_task_or_404(db, task_id)
    db.delete(task)
    db.commit()
