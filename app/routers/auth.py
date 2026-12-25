from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.services.auth_service import AuthService
from app.schemas.user import (
    UserCreate, LoginRequest, TokenResponse,
    TokenRefreshRequest, TokenRefreshResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description="Create a new user account and return access and refresh tokens.",
)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """
    Register a new user with email and password.

    - **username**: User's display name
    - **email**: Valid email address (must be unique)
    - **password**: Password (minimum 8 characters)

    Returns access token and refresh token.
    """
    service = AuthService(db)
    return service.register(user_data)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login user",
    description="Authenticate user with email and password.",
)
def login(credentials: LoginRequest, db: Session = Depends(get_db)):
    """
    Login with email and password.

    - **email**: User's email address
    - **password**: User's password

    Returns access token and refresh token.
    """
    service = AuthService(db)
    return service.login(credentials.email, credentials.password)


@router.post(
    "/refresh",
    response_model=TokenRefreshResponse,
    summary="Refresh access token",
    description="Get a new access token using a valid refresh token.",
)
def refresh_token(token_data: TokenRefreshRequest, db: Session = Depends(get_db)):
    """
    Refresh access token using a valid refresh token.

    - **refresh_token**: Valid refresh token

    Returns new access token.
    """
    service = AuthService(db)
    access_token = service.refresh_access_token(token_data.refresh_token)
    return TokenRefreshResponse(access_token=access_token)


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Logout user",
    description="Revoke refresh token.",
)
def logout(token_data: TokenRefreshRequest, db: Session = Depends(get_db)):
    """
    Logout user by revoking the refresh token.

    - **refresh_token**: Refresh token to revoke
    """
    service = AuthService(db)
    service.logout(token_data.refresh_token)
