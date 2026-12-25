from sqlalchemy.orm import Session
from typing import Optional, List
from uuid import UUID

from app.models.comment import Comment
from app.schemas.comment import CommentCreate, CommentUpdate


class CommentRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, comment_id: UUID) -> Optional[Comment]:
        return self.db.query(Comment).filter(Comment.id == comment_id).first()

    def get_task_comments(self, task_id: UUID) -> List[Comment]:
        return self.db.query(Comment).filter(
            Comment.task_id == task_id
        ).order_by(Comment.created_at.asc()).all()

    def create(self, task_id: UUID, user_id: UUID, comment_data: CommentCreate) -> Comment:
        comment = Comment(
            task_id=task_id,
            user_id=user_id,
            content=comment_data.content
        )
        self.db.add(comment)
        self.db.commit()
        self.db.refresh(comment)
        return comment

    def update(self, comment: Comment, comment_data: CommentUpdate) -> Comment:
        comment.content = comment_data.content
        self.db.commit()
        self.db.refresh(comment)
        return comment

    def delete(self, comment: Comment) -> None:
        self.db.delete(comment)
        self.db.commit()
