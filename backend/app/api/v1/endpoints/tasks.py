from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from typing import Optional
from app.db.base import get_db
from app.schemas.schemas import (
    TaskCreate, TaskUpdate, TaskAssign, TaskStatusUpdate,
    TaskOut, PaginatedTasks,
)
from app.services import task_service
from app.core.deps import get_current_user
from app.models.models import User, TaskStatus

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.post(
    "/",
    response_model=TaskOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create task",
)
def create_task(
    data: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return task_service.create_task(db, data, current_user)


@router.get("/", response_model=PaginatedTasks, summary="List tasks with filters")
def list_tasks(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    project_id: Optional[int] = Query(None, description="Filter by project"),
    status: Optional[TaskStatus] = Query(None, description="Filter by status"),
    assigned_to: Optional[int] = Query(None, description="Filter by assigned user"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return task_service.list_tasks(db, page, page_size, project_id, status, assigned_to)


@router.get("/{task_id}", response_model=TaskOut, summary="Get task by ID")
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return task_service.get_task(db, task_id)


@router.patch("/{task_id}", response_model=TaskOut, summary="Update task")
def update_task(
    task_id: int,
    data: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return task_service.update_task(db, task_id, data, current_user)


@router.post(
    "/{task_id}/assign",
    response_model=TaskOut,
    summary="Assign task to user",
)
def assign_task(
    task_id: int,
    data: TaskAssign,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return task_service.assign_task(db, task_id, data, current_user)


@router.patch(
    "/{task_id}/status",
    response_model=TaskOut,
    summary="Update task status",
)
def update_task_status(
    task_id: int,
    data: TaskStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return task_service.update_task_status(db, task_id, data, current_user)


@router.delete(
    "/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete task",
)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task_service.delete_task(db, task_id, current_user)
