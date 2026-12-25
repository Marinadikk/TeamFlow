from sqlalchemy.orm import Session
from uuid import UUID

from app.core.security import hash_password, verify_password
from app.core.exceptions import BadRequestException, UnauthorizedException
from app.repositories.user_repository import UserRepository
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.schemas.user import UserUpdate, PasswordChange
from app.models.user import User


class UserService:
    def __init__(self, db: Session):
        self.db = db
        self.user_repo = UserRepository(db)
        self.token_repo = RefreshTokenRepository(db)

    def get_current_user(self, user_id: UUID) -> User:
        """Get user by ID"""
        return self.user_repo.get_by_id(user_id)

    def update_profile(self, user_id: UUID, user_data: UserUpdate) -> User:
        """Update user profile"""
        user = self.user_repo.get_by_id(user_id)
        
        # Check if email is being changed and already exists
        if user_data.email and user_data.email != user.email:
            existing = self.user_repo.get_by_email(user_data.email)
            if existing:
                raise BadRequestException(
                    detail="Email already in use",
                    code="EMAIL_EXISTS"
                )
        
        return self.user_repo.update(user, user_data)

    def change_password(self, user_id: UUID, password_data: PasswordChange) -> User:
        """Change user password"""
        user = self.user_repo.get_by_id(user_id)
        
        # Verify old password
        if not verify_password(password_data.old_password, user.password_hash):
            raise UnauthorizedException(
                detail="Invalid current password",
                code="INVALID_PASSWORD"
            )
        
        # Hash and update new password
        new_hash = hash_password(password_data.new_password)
        return self.user_repo.update_password(user, new_hash)

    def delete_account(self, user_id: UUID) -> None:
        """Delete user account"""
        user = self.user_repo.get_by_id(user_id)
        self.user_repo.delete(user)
