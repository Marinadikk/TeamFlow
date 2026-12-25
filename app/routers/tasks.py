from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID
from datetime import date

from app.database.session import get_db
from app.core.dependencies import get_current_user
from app.services.task_service import TaskService
from app.schemas.task import (
    TaskCreate, TaskUpdate, TaskResponse,
    TaskListResponse, TaskHistoryResponse,
)
from app.models.user import User

router = APIRouter(tags=["Tasks"])


@router.post(
    "/projects/{project_id}/tasks",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a task",
    description="Create a new task in a project.",
)
def create_task(
    project_id: UUID,
    task_data: TaskCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = TaskService(db)
    return service.create_task(project_id, current_user.id, task_data)


@router.get(
    "/projects/{project_id}/tasks",
    response_model=TaskListResponse,
    summary="Get project tasks",
    description="Retrieve tasks with filtering, sorting, and pagination.",
)
def get_project_tasks(
    project_id: UUID,
    status: Optional[str] = Query(None, pattern="^(todo|in_progress|review|done)$"),
    priority: Optional[str] = Query(None, pattern="^(low|medium|high|critical)$"),
    assignee_id: Optional[UUID] = None,
    search: Optional[str] = None,
    due_date_from: Optional[date] = None,
    due_date_to: Optional[date] = None,
    sort_by: str = Query("created_at", pattern="^(created_at|updated_at|due_date|priority|title)$"),
    order: str = Query("desc", pattern="^(asc|desc)$"),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get all tasks in a project with optional filters.

    **Filters:** status, priority, assignee_id, search (title+description),
    due_date_from, due_date_to.

    **Sorting:** sort_by one of created_at / updated_at / due_date / priority / title;
    order asc or desc.

    **Pagination:** page (≥1), limit (1–100).
    """
    service = TaskService(db)
    return service.get_project_tasks(
        project_id=project_id,
        user_id=current_user.id,
        status=status,
        priority=priority,
        assignee_id=assignee_id,
        search=search,
        due_date_from=due_date_from,
        due_date_to=due_date_to,
        sort_by=sort_by,
        order=order,
        page=page,
        limit=limit,
    )


@router.get(
    "/tasks/{task_id}",
    response_model=TaskResponse,
    summary="Get task details",
    description="Retrieve details of a specific task.",
)
def get_task(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = TaskService(db)
    return service.get_task(task_id, current_user.id)


@router.patch(
    "/tasks/{task_id}",
    response_model=TaskResponse,
    summary="Update task",
    description="Update task fields. All fields are optional.",
)
def update_task(
    task_id: UUID,
    task_data: TaskUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Update a task. Any changed field is automatically recorded in task history.

    Requires project membership.
    """
    service = TaskService(db)
    return service.update_task(task_id, current_user.id, task_data)


@router.delete(
    "/tasks/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete task",
    description="Delete a task (admin or owner role required).",
)
def delete_task(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = TaskService(db)
    service.delete_task(task_id, current_user.id)


@router.get(
    "/tasks/{task_id}/history",
    response_model=List[TaskHistoryResponse],
    summary="Get task history",
    description="Retrieve the full change history for a task.",
)
def get_task_history(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = TaskService(db)
    return service.get_task_history(task_id, current_user.id)
