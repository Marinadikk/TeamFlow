from sqlalchemy.orm import Session, joinedload
from typing import Optional, List
from uuid import UUID

from app.models.project_member import ProjectMember


class ProjectMemberRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_project_and_user(self, project_id: UUID, user_id: UUID) -> Optional[ProjectMember]:
        return self.db.query(ProjectMember).filter(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id
        ).first()

    def get_project_members(self, project_id: UUID) -> List[ProjectMember]:
        return self.db.query(ProjectMember).options(
            joinedload(ProjectMember.user)
        ).filter(
            ProjectMember.project_id == project_id
        ).all()

    def add_member(self, project_id: UUID, user_id: UUID, role: str) -> ProjectMember:
        member = ProjectMember(
            project_id=project_id,
            user_id=user_id,
            role=role
        )
        self.db.add(member)
        self.db.commit()
        self.db.refresh(member)
        return member

    def update_role(self, member: ProjectMember, role: str) -> ProjectMember:
        member.role = role
        self.db.commit()
        self.db.refresh(member)
        return member

    def remove_member(self, member: ProjectMember) -> None:
        self.db.delete(member)
        self.db.commit()

    def count_owners(self, project_id: UUID) -> int:
        return self.db.query(ProjectMember).filter(
            ProjectMember.project_id == project_id,
            ProjectMember.role == "owner"
        ).count()
