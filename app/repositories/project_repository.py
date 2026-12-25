from sqlalchemy.orm import Session
from typing import Optional, List
from uuid import UUID

from app.models.project import Project
from app.models.project_member import ProjectMember
from app.schemas.project import ProjectCreate, ProjectUpdate


class ProjectRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, project_id: UUID) -> Optional[Project]:
        return self.db.query(Project).filter(Project.id == project_id).first()

    def get_user_projects(self, user_id: UUID) -> List[Project]:
        """Get all projects where user is a member"""
        return self.db.query(Project).join(ProjectMember).filter(
            ProjectMember.user_id == user_id
        ).all()

    def create(self, owner_id: UUID, project_data: ProjectCreate) -> Project:
        project = Project(
            name=project_data.name,
            description=project_data.description,
            owner_id=owner_id
        )
        self.db.add(project)
        self.db.flush()
        
        # Add owner as member
        member = ProjectMember(
            project_id=project.id,
            user_id=owner_id,
            role="owner"
        )
        self.db.add(member)
        self.db.commit()
        self.db.refresh(project)
        return project

    def update(self, project: Project, project_data: ProjectUpdate) -> Project:
        update_data = project_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(project, field, value)
        self.db.commit()
        self.db.refresh(project)
        return project

    def delete(self, project: Project) -> None:
        self.db.delete(project)
        self.db.commit()
