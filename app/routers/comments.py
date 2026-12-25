from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID

from app.database.session import get_db
from app.core.dependencies import get_current_user
from app.services.comment_service import CommentService
from app.schemas.comment import CommentCreate, CommentUpdate, CommentResponse
from app.models.user import User

router = APIRouter(tags=["Comments"])


@router.post(
    "/tasks/{task_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a comment",
    description="Add a comment to a task"
)
def create_comment(
    task_id: UUID,
    comment_data: CommentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Add a comment to a task.
    
    - **content**: Comment text (required)
    
    Requires project membership.
    """
    service = CommentService(db)
    return service.create_comment(task_id, current_user.id, comment_data)


@router.get(
    "/tasks/{task_id}/comments",
    response_model=List[CommentResponse],
    summary="Get task comments",
    description="Retrieve all comments for a task"
)
def get_task_comments(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get all comments for a task.
    
    Comments are ordered by creation time (oldest first).
    Requires project membership.
    """
    service = CommentService(db)
    return service.get_task_comments(task_id, current_user.id)


@router.patch(
    "/comments/{comment_id}",
    response_model=CommentResponse,
    summary="Update comment",
    description="Update a comment (own comments or moderator)"
)
def update_comment(
    comment_id: UUID,
    comment_data: CommentUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update a comment.
    
    - **content**: New comment text (required)
    
    Users can edit their own comments.
    Project owners and admins can edit any comment.
    """
    service = CommentService(db)
    return service.update_comment(comment_id, current_user.id, comment_data)


@router.delete(
    "/comments/{comment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete comment",
    description="Delete a comment (own comments or moderator)"
)
def delete_comment(
    comment_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete a comment permanently.
    
    Users can delete their own comments.
    Project owners and admins can delete any comment.
    """
    service = CommentService(db)
    service.delete_comment(comment_id, current_user.id)
