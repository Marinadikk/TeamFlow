from sqlalchemy import Column, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
import uuid

from app.database.session import Base
from app.models._types import GUID


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class TaskHistory(Base):
    __tablename__ = "task_history"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    task_id = Column(GUID(), ForeignKey("tasks.id"), nullable=False, index=True)
    user_id = Column(GUID(), ForeignKey("users.id"), nullable=False)
    field_name = Column(String, nullable=False)
    old_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=True)
    created_at = Column(DateTime, default=_utcnow, nullable=False, index=True)

    # Relationships
    task = relationship("Task", back_populates="history")
    user = relationship("User", back_populates="task_history")
