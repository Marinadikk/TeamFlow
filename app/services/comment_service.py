from sqlalchemy.orm import Session
from typing import List
from uuid import UUID

from app.core.exceptions import NotFoundException
from app.repositories.comment_repository import CommentRepository
from app.services.permission_service import PermissionService
from app.schemas.comment import CommentCreate, CommentUpdate
from app.models.comment import Comment


class CommentService:
    def __init__(self, db: Session):
        self.db = db
        self.comment_repo = CommentRepository(db)
        self.permission_service = PermissionService(db)

    def create_comment(self, task_id: UUID, user_id: UUID, comment_data: CommentCreate) -> Comment:
        """Create a new comment"""
        # Check task access
        self.permission_service.check_task_access(task_id, user_id)
        
        return self.comment_repo.create(task_id, user_id, comment_data)

    def get_task_comments(self, task_id: UUID, user_id: UUID) -> List[Comment]:
        """Get all comments for a task"""
        # Check task access
        self.permission_service.check_task_access(task_id, user_id)
        
        return self.comment_repo.get_task_comments(task_id)

    def update_comment(self, comment_id: UUID, user_id: UUID, comment_data: CommentUpdate) -> Comment:
        """Update a comment"""
        # Check if user owns comment or is moderator
        self.permission_service.check_comment_owner_or_moderator(comment_id, user_id)
        
        comment = self.comment_repo.get_by_id(comment_id)
        if not comment:
            raise NotFoundException(detail="Comment not found", code="COMMENT_NOT_FOUND")
        
        return self.comment_repo.update(comment, comment_data)

    def delete_comment(self, comment_id: UUID, user_id: UUID) -> None:
        """Delete a comment"""
        # Check if user owns comment or is moderator
        self.permission_service.check_comment_owner_or_moderator(comment_id, user_id)
        
        comment = self.comment_repo.get_by_id(comment_id)
        if not comment:
            raise NotFoundException(detail="Comment not found", code="COMMENT_NOT_FOUND")
        
        self.comment_repo.delete(comment)
