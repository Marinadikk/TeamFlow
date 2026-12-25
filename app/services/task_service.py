from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
from uuid import UUID
from datetime import date

from app.core.exceptions import NotFoundException, BadRequestException
from app.repositories.task_repository import TaskRepository
from app.repositories.task_history_repository import TaskHistoryRepository
from app.repositories.project_member_repository import ProjectMemberRepository
from app.services.permission_service import PermissionService
from app.schemas.task import TaskCreate, TaskUpdate
from app.models.task import Task
from app.models.task_history import TaskHistory


class TaskService:
    def __init__(self, db: Session):
        self.db = db
        self.task_repo = TaskRepository(db)
        self.history_repo = TaskHistoryRepository(db)
        self.member_repo = ProjectMemberRepository(db)
        self.permission_service = PermissionService(db)

    def create_task(self, project_id: UUID, user_id: UUID, task_data: TaskCreate) -> Task:
        """Create a new task."""
        self.permission_service.check_project_access(project_id, user_id)

        if task_data.assignee_id:
            if not self.member_repo.get_by_project_and_user(project_id, task_data.assignee_id):
                raise BadRequestException(
                    detail="Assignee must be a project member",
                    code="INVALID_ASSIGNEE",
                )

        return self.task_repo.create(project_id, user_id, task_data)

    def get_project_tasks(
        self,
        project_id: UUID,
        user_id: UUID,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        assignee_id: Optional[UUID] = None,
        search: Optional[str] = None,
        due_date_from: Optional[date] = None,
        due_date_to: Optional[date] = None,
        sort_by: str = "created_at",
        order: str = "desc",
        page: int = 1,
        limit: int = 50,
    ) -> Dict[str, Any]:
        """Return tasks with filtering, sorting, and pagination."""
        self.permission_service.check_project_access(project_id, user_id)

        valid_sort_fields = {"created_at", "updated_at", "due_date", "priority", "title"}
        if sort_by not in valid_sort_fields:
            sort_by = "created_at"
        if order not in ("asc", "desc"):
            order = "desc"
        limit = max(1, min(limit, 100))

        tasks, total = self.task_repo.get_project_tasks(
            project_id=project_id,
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

        return {
            "tasks": tasks,
            "total": total,
            "page": page,
            "limit": limit,
            "pages": max(1, (total + limit - 1) // limit),
        }

    def get_task(self, task_id: UUID, user_id: UUID) -> Task:
        """Return a task the user has access to."""
        # check_task_access raises 404 if task not found, 403 if not a member
        self.permission_service.check_task_access(task_id, user_id)
        return self.task_repo.get_by_id(task_id)

    def update_task(self, task_id: UUID, user_id: UUID, task_data: TaskUpdate) -> Task:
        """Update a task and record history atomically."""
        task = self.task_repo.get_by_id(task_id)
        if not task:
            raise NotFoundException(detail="Task not found", code="TASK_NOT_FOUND")

        self.permission_service.check_task_access(task_id, user_id)

        if task_data.assignee_id is not None:
            if not self.member_repo.get_by_project_and_user(task.project_id, task_data.assignee_id):
                raise BadRequestException(
                    detail="Assignee must be a project member",
                    code="INVALID_ASSIGNEE",
                )

        # Capture changes BEFORE the update
        changes = self._track_changes(task, task_data)

        # Apply the update (does its own commit)
        updated_task = self.task_repo.update(task, task_data)

        # Write history records inside the same session; flush so they get the
        # same transaction but let the final commit come from task_repo.update.
        for field_name, (old_val, new_val) in changes.items():
            self.history_repo.create(
                task_id=updated_task.id,
                user_id=user_id,
                field_name=field_name,
                old_value=str(old_val) if old_val is not None else None,
                new_value=str(new_val) if new_val is not None else None,
            )
        # Commit the history records (task_repo.update already committed the task)
        self.db.commit()

        return updated_task

    def delete_task(self, task_id: UUID, user_id: UUID) -> None:
        """Delete a task (admin/owner only)."""
        task = self.task_repo.get_by_id(task_id)
        if not task:
            raise NotFoundException(detail="Task not found", code="TASK_NOT_FOUND")

        self.permission_service.check_project_admin(task.project_id, user_id)
        self.task_repo.delete(task)

    def get_task_history(self, task_id: UUID, user_id: UUID) -> List[TaskHistory]:
        """Return change history for a task."""
        self.permission_service.check_task_access(task_id, user_id)
        return self.history_repo.get_task_history(task_id)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _track_changes(self, task: Task, task_data: TaskUpdate) -> Dict[str, Any]:
        """Return {field: (old, new)} for fields that actually changed."""
        changes: Dict[str, Any] = {}
        update_dict = task_data.model_dump(exclude_unset=True)
        tracked = ["title", "description", "assignee_id", "status", "priority", "due_date"]
        for field in tracked:
            if field in update_dict:
                old = getattr(task, field)
                new = update_dict[field]
                if old != new:
                    changes[field] = (old, new)
        return changes
