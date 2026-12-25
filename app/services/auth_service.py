from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
import jwt

from app.core.security import (
    hash_password, verify_password,
    create_access_token, create_refresh_token,
    decode_token, hash_token,
)
from app.core.config import settings
from app.core.exceptions import UnauthorizedException, ConflictException
from app.repositories.user_repository import UserRepository
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.schemas.user import UserCreate, TokenResponse


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.user_repo = UserRepository(db)
        self.token_repo = RefreshTokenRepository(db)

    def register(self, user_data: UserCreate) -> TokenResponse:
        """Register a new user and return tokens."""
        if self.user_repo.get_by_email(user_data.email):
            raise ConflictException(
                detail="Email already registered",
                code="EMAIL_EXISTS",
            )
        password_hash = hash_password(user_data.password)
        user = self.user_repo.create(user_data, password_hash)
        return self._generate_tokens(str(user.id))

    def login(self, email: str, password: str) -> TokenResponse:
        """Authenticate user and return tokens."""
        user = self.user_repo.get_by_email(email)
        if not user or not verify_password(password, user.password_hash):
            raise UnauthorizedException(
                detail="Invalid email or password",
                code="INVALID_CREDENTIALS",
            )
        return self._generate_tokens(str(user.id))

    def refresh_access_token(self, refresh_token: str) -> str:
        """Return a new access token given a valid, non-revoked refresh token."""
        try:
            payload = decode_token(refresh_token)
        except jwt.ExpiredSignatureError:
            raise UnauthorizedException(detail="Refresh token expired", code="TOKEN_EXPIRED")
        except jwt.JWTError:
            raise UnauthorizedException(detail="Invalid refresh token", code="INVALID_TOKEN")

        if payload.get("type") != "refresh":
            raise UnauthorizedException(detail="Invalid token type", code="INVALID_TOKEN_TYPE")

        user_id = payload.get("sub")
        if not user_id:
            raise UnauthorizedException(detail="Invalid token payload", code="INVALID_TOKEN")

        token_hash_value = hash_token(refresh_token)
        db_token = self.token_repo.get_by_hash(token_hash_value)
        if not db_token:
            raise UnauthorizedException(detail="Token not found or revoked", code="TOKEN_REVOKED")

        if db_token.expires_at < _utcnow():
            raise UnauthorizedException(detail="Refresh token expired", code="TOKEN_EXPIRED")

        return create_access_token({"sub": user_id})

    def logout(self, refresh_token: str) -> None:
        """Revoke the given refresh token."""
        token_hash_value = hash_token(refresh_token)
        db_token = self.token_repo.get_by_hash(token_hash_value)
        if db_token:
            self.token_repo.revoke(db_token)

    # ------------------------------------------------------------------
    def _generate_tokens(self, user_id: str) -> TokenResponse:
        access_token = create_access_token({"sub": user_id})
        refresh_token = create_refresh_token({"sub": user_id})

        token_hash_value = hash_token(refresh_token)
        expires_at = _utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        self.token_repo.create(user_id, token_hash_value, expires_at)

        return TokenResponse(access_token=access_token, refresh_token=refresh_token)
