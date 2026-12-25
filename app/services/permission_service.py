from uuid import UUID
from sqlalchemy.orm import Session

from app.repositories.project_member_repository import ProjectMemberRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.comment_repository import CommentRepository
from app.core.exceptions import ForbiddenException, NotFoundException


class PermissionService:
    def __init__(self, db: Session):
        self.db = db
        self.member_repo = ProjectMemberRepository(db)
        self.task_repo = TaskRepository(db)
        self.comment_repo = CommentRepository(db)

    def get_user_project_role(self, project_id: UUID, user_id: UUID) -> str:
        """Get user's role in a project. Raises exception if not a member."""
        member = self.member_repo.get_by_project_and_user(project_id, user_id)
        if not member:
            raise ForbiddenException(
                detail="You are not a member of this project",
                code="NOT_PROJECT_MEMBER"
            )
        return member.role

    def check_project_access(self, project_id: UUID, user_id: UUID) -> str:
        """Check if user has access to project. Returns role."""
        return self.get_user_project_role(project_id, user_id)

    def check_project_owner(self, project_id: UUID, user_id: UUID) -> None:
        """Check if user is project owner"""
        role = self.get_user_project_role(project_id, user_id)
        if role != "owner":
            raise ForbiddenException(
                detail="Only project owner can perform this action",
                code="OWNER_REQUIRED"
            )

    def check_project_admin(self, project_id: UUID, user_id: UUID) -> None:
        """Check if user is owner or admin"""
        role = self.get_user_project_role(project_id, user_id)
        if role not in ["owner", "admin"]:
            raise ForbiddenException(
                detail="Admin or owner role required",
                code="ADMIN_REQUIRED"
            )

    def check_task_access(self, task_id: UUID, user_id: UUID) -> str:
        """Check if user has access to task through project membership. Returns role."""
        task = self.task_repo.get_by_id(task_id)
        if not task:
            raise NotFoundException(detail="Task not found", code="TASK_NOT_FOUND")
        
        return self.get_user_project_role(task.project_id, user_id)

    def check_comment_owner_or_moderator(self, comment_id: UUID, user_id: UUID) -> None:
        """Check if user owns comment or is project admin/owner"""
        comment = self.comment_repo.get_by_id(comment_id)
        if not comment:
            raise NotFoundException(detail="Comment not found", code="COMMENT_NOT_FOUND")
        
        # Allow comment owner
        if comment.user_id == user_id:
            return
        
        # Check if user is admin or owner of the project
        task = self.task_repo.get_by_id(comment.task_id)
        if task:
            role = self.get_user_project_role(task.project_id, user_id)
            if role in ["owner", "admin"]:
                return
        
        raise ForbiddenException(
            detail="You can only edit your own comments",
            code="COMMENT_ACCESS_DENIED"
        )
