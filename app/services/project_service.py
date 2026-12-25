from sqlalchemy.orm import Session
from typing import List
from uuid import UUID

from app.core.exceptions import NotFoundException, BadRequestException, ForbiddenException
from app.repositories.project_repository import ProjectRepository
from app.repositories.project_member_repository import ProjectMemberRepository
from app.repositories.user_repository import UserRepository
from app.services.permission_service import PermissionService
from app.schemas.project import ProjectCreate, ProjectUpdate, ProjectMemberAdd, ProjectMemberUpdate
from app.models.project import Project
from app.models.project_member import ProjectMember


class ProjectService:
    def __init__(self, db: Session):
        self.db = db
        self.project_repo = ProjectRepository(db)
        self.member_repo = ProjectMemberRepository(db)
        self.user_repo = UserRepository(db)
        self.permission_service = PermissionService(db)

    def create_project(self, user_id: UUID, project_data: ProjectCreate) -> Project:
        """Create a new project"""
        return self.project_repo.create(user_id, project_data)

    def get_user_projects(self, user_id: UUID) -> List[Project]:
        """Get all projects for a user"""
        return self.project_repo.get_user_projects(user_id)

    def get_project(self, project_id: UUID, user_id: UUID) -> Project:
        """Get a specific project"""
        project = self.project_repo.get_by_id(project_id)
        if not project:
            raise NotFoundException(detail="Project not found", code="PROJECT_NOT_FOUND")
        
        # Check access
        self.permission_service.check_project_access(project_id, user_id)
        return project

    def update_project(self, project_id: UUID, user_id: UUID, project_data: ProjectUpdate) -> Project:
        """Update project"""
        project = self.project_repo.get_by_id(project_id)
        if not project:
            raise NotFoundException(detail="Project not found", code="PROJECT_NOT_FOUND")
        
        # Only owner or admin can update
        self.permission_service.check_project_admin(project_id, user_id)
        return self.project_repo.update(project, project_data)

    def delete_project(self, project_id: UUID, user_id: UUID) -> None:
        """Delete project"""
        project = self.project_repo.get_by_id(project_id)
        if not project:
            raise NotFoundException(detail="Project not found", code="PROJECT_NOT_FOUND")
        
        # Only owner can delete
        self.permission_service.check_project_owner(project_id, user_id)
        self.project_repo.delete(project)

    def add_member(self, project_id: UUID, user_id: UUID, member_data: ProjectMemberAdd) -> ProjectMember:
        """Add a member to project"""
        # Check if project exists
        project = self.project_repo.get_by_id(project_id)
        if not project:
            raise NotFoundException(detail="Project not found", code="PROJECT_NOT_FOUND")
        
        # Check if requester has permission (admin or owner)
        self.permission_service.check_project_admin(project_id, user_id)
        
        # Find user by email
        new_user = self.user_repo.get_by_email(member_data.email)
        if not new_user:
            raise NotFoundException(
                detail="User with this email not found",
                code="USER_NOT_FOUND"
            )
        
        # Check if already a member
        existing = self.member_repo.get_by_project_and_user(project_id, new_user.id)
        if existing:
            raise BadRequestException(
                detail="User is already a project member",
                code="ALREADY_MEMBER"
            )
        
        # Add member
        return self.member_repo.add_member(project_id, new_user.id, member_data.role)

    def get_members(self, project_id: UUID, user_id: UUID) -> List[ProjectMember]:
        """Get all project members"""
        # Check access
        self.permission_service.check_project_access(project_id, user_id)
        return self.member_repo.get_project_members(project_id)

    def update_member_role(
        self, 
        project_id: UUID, 
        target_user_id: UUID, 
        requester_id: UUID, 
        role_data: ProjectMemberUpdate
    ) -> ProjectMember:
        """Update member role"""
        # Check if requester is owner
        self.permission_service.check_project_owner(project_id, requester_id)
        
        # Get member
        member = self.member_repo.get_by_project_and_user(project_id, target_user_id)
        if not member:
            raise NotFoundException(detail="Member not found", code="MEMBER_NOT_FOUND")
        
        # Update role
        return self.member_repo.update_role(member, role_data.role)

    def remove_member(self, project_id: UUID, target_user_id: UUID, requester_id: UUID) -> None:
        """Remove member from project"""
        # Check if requester has permission
        self.permission_service.check_project_admin(project_id, requester_id)
        
        # Get member
        member = self.member_repo.get_by_project_and_user(project_id, target_user_id)
        if not member:
            raise NotFoundException(detail="Member not found", code="MEMBER_NOT_FOUND")
        
        # Owners cannot be removed through the regular member-removal endpoint
        if member.role == "owner":
            raise BadRequestException(
                detail="Cannot remove an owner via this endpoint. Transfer ownership first.",
                code="CANNOT_REMOVE_OWNER",
            )

        self.member_repo.remove_member(member)
