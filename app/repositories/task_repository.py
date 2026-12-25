from sqlalchemy.orm import Session
from sqlalchemy import or_, func
from typing import Optional, List, Tuple
from uuid import UUID
from datetime import date

from app.models.task import Task
from app.schemas.task import TaskCreate, TaskUpdate


class TaskRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, task_id: UUID) -> Optional[Task]:
        return self.db.query(Task).filter(Task.id == task_id).first()

    def get_project_tasks(
        self,
        project_id: UUID,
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
    ) -> Tuple[List[Task], int]:
        """Return (tasks, total) with filtering / sorting / pagination."""
        query = self.db.query(Task).filter(Task.project_id == project_id)

        if status:
            query = query.filter(Task.status == status)
        if priority:
            query = query.filter(Task.priority == priority)
        if assignee_id:
            query = query.filter(Task.assignee_id == assignee_id)
        if search:
            # Use lower() for case-insensitive search that works on SQLite too
            pattern = f"%{search.lower()}%"
            query = query.filter(
                or_(
                    func.lower(Task.title).like(pattern),
                    func.lower(Task.description).like(pattern),
                )
            )
        if due_date_from:
            query = query.filter(Task.due_date >= due_date_from)
        if due_date_to:
            query = query.filter(Task.due_date <= due_date_to)

        total = query.count()

        # Safe whitelist-based sort; never accept user string directly in SQL
        sort_map = {
            "created_at": Task.created_at,
            "updated_at": Task.updated_at,
            "due_date": Task.due_date,
            "priority": Task.priority,
            "title": Task.title,
        }
        sort_col = sort_map.get(sort_by, Task.created_at)
        query = query.order_by(sort_col.asc() if order == "asc" else sort_col.desc())

        offset = (page - 1) * limit
        tasks = query.offset(offset).limit(limit).all()
        return tasks, total

    def create(self, project_id: UUID, creator_id: UUID, task_data: TaskCreate) -> Task:
        task = Task(
            project_id=project_id,
            creator_id=creator_id,
            title=task_data.title,
            description=task_data.description,
            assignee_id=task_data.assignee_id,
            status=task_data.status,
            priority=task_data.priority,
            due_date=task_data.due_date,
        )
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def update(self, task: Task, task_data: TaskUpdate) -> Task:
        for field, value in task_data.model_dump(exclude_unset=True).items():
            setattr(task, field, value)
        self.db.commit()
        self.db.refresh(task)
        return task

    def delete(self, task: Task) -> None:
        self.db.delete(task)
        self.db.commit()
