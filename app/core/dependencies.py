from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
import jwt

from app.database.session import get_db
from app.core.security import decode_token
from app.core.exceptions import UnauthorizedException
from app.repositories.user_repository import UserRepository
from app.models.user import User

security = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
) -> User:
    """Validate the Bearer token and return the corresponding User."""
    token = credentials.credentials

    try:
        payload = decode_token(token)
    except jwt.ExpiredSignatureError:
        raise UnauthorizedException(detail="Token expired", code="TOKEN_EXPIRED")
    except jwt.PyJWTError:
        raise UnauthorizedException(detail="Invalid token", code="INVALID_TOKEN")

    if payload.get("type") != "access":
        raise UnauthorizedException(detail="Invalid token type", code="INVALID_TOKEN_TYPE")

    user_id: str = payload.get("sub")
    if not user_id:
        raise UnauthorizedException(detail="Invalid token payload", code="INVALID_TOKEN")

    user = UserRepository(db).get_by_id(user_id)
    if user is None:
        raise UnauthorizedException(detail="User not found", code="USER_NOT_FOUND")

    return user
