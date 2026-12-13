from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import InvalidTokenError, decode_access_token
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService
from app.services.booking_service import BookingService
from app.services.event_service import EventService


_bearer_scheme = HTTPBearer(auto_error=False)
_DatabaseSession = Annotated[Session, Depends(get_db)]
_BearerCredentials = Annotated[
    HTTPAuthorizationCredentials | None,
    Depends(_bearer_scheme),
]


def get_auth_service(session: _DatabaseSession) -> AuthService:
    """Provide an authentication service for the request session."""
    return AuthService(session)


def get_event_service(session: _DatabaseSession) -> EventService:
    """Provide an event service for the request session."""
    return EventService(session)


def get_booking_service(session: _DatabaseSession) -> BookingService:
    """Provide a booking service for the request session."""
    return BookingService(session)


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    credentials: _BearerCredentials,
    session: _DatabaseSession,
) -> User:
    """Validate bearer credentials and return their existing user."""
    if credentials is None:
        raise _unauthorized()

    try:
        claims = decode_access_token(credentials.credentials)
        user_id = int(claims["sub"])
    except (InvalidTokenError, TypeError, ValueError):
        raise _unauthorized() from None

    user = UserRepository(session).get_by_id(user_id)
    if user is None:
        raise _unauthorized()
    return user


def require_admin(user: Annotated[User, Depends(get_current_user)]) -> User:
    """Return the current user only if they have the admin role."""
    if user.role != UserRole.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access required",
        )
    return user
