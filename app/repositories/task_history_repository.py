from sqlalchemy.orm import Session
from typing import List
from uuid import UUID

from app.models.task_history import TaskHistory


class TaskHistoryRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, task_id: UUID, user_id: UUID, field_name: str, old_value: str, new_value: str) -> TaskHistory:
        history = TaskHistory(
            task_id=task_id,
            user_id=user_id,
            field_name=field_name,
            old_value=old_value,
            new_value=new_value
        )
        self.db.add(history)
        self.db.flush()
        return history

    def get_task_history(self, task_id: UUID) -> List[TaskHistory]:
        return self.db.query(TaskHistory).filter(
            TaskHistory.task_id == task_id
        ).order_by(TaskHistory.created_at.desc()).all()
