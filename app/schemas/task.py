from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime, date
from uuid import UUID
from typing import Optional, List


class TaskBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=500)
    description: Optional[str] = None
    status: str = Field("todo", pattern="^(todo|in_progress|review|done)$")
    priority: str = Field("medium", pattern="^(low|medium|high|critical)$")
    due_date: Optional[date] = None


class TaskCreate(TaskBase):
    assignee_id: Optional[UUID] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=500)
    description: Optional[str] = None
    assignee_id: Optional[UUID] = None
    status: Optional[str] = Field(None, pattern="^(todo|in_progress|review|done)$")
    priority: Optional[str] = Field(None, pattern="^(low|medium|high|critical)$")
    due_date: Optional[date] = None


class TaskResponse(TaskBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    creator_id: UUID
    assignee_id: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime


class TaskListResponse(BaseModel):
    """Paginated task list."""
    tasks: List[TaskResponse]
    total: int
    page: int
    limit: int
    pages: int


class TaskHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    task_id: UUID
    user_id: UUID
    field_name: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    created_at: datetime
