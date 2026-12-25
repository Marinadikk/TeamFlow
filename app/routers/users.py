from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.core.dependencies import get_current_user
from app.services.user_service import UserService
from app.schemas.user import UserResponse, UserUpdate, PasswordChange
from app.models.user import User

router = APIRouter(prefix="/users", tags=["Users"])


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user profile",
    description="Retrieve the authenticated user's profile information"
)
def get_current_user_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get current authenticated user's profile.
    
    Requires valid JWT access token in Authorization header.
    """
    return current_user


@router.patch(
    "/me",
    response_model=UserResponse,
    summary="Update user profile",
    description="Update the authenticated user's profile information"
)
def update_profile(
    user_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update current user's profile.
    
    - **username**: New username (optional)
    - **email**: New email address (optional, must be unique)
    - **avatar_url**: New avatar URL (optional)
    """
    service = UserService(db)
    return service.update_profile(current_user.id, user_data)


@router.patch(
    "/me/password",
    response_model=UserResponse,
    summary="Change password",
    description="Change the authenticated user's password"
)
def change_password(
    password_data: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Change current user's password.
    
    - **old_password**: Current password
    - **new_password**: New password (minimum 8 characters)
    """
    service = UserService(db)
    return service.change_password(current_user.id, password_data)


@router.delete(
    "/me",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete user account",
    description="Permanently delete the authenticated user's account"
)
def delete_account(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete current user's account.
    
    This action is permanent and cannot be undone.
    """
    service = UserService(db)
    service.delete_account(current_user.id)
