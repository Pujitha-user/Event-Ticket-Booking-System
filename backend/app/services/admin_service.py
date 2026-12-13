from sqlalchemy.orm import Session
from pydantic import ValidationError

from app.core.security import hash_password
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.auth import RegisterRequest


def create_or_promote_admin(
    session: Session,
    name: str,
    email: str,
    password: str,
) -> tuple[User, str]:
    """Create an admin, promote an existing user, or leave an admin unchanged."""
    try:
        request = RegisterRequest(name=name, email=email, password=password)
    except ValidationError as error:
        raise ValueError(str(error)) from error

    normalized_email = str(request.email).strip().lower()
    user_repository = UserRepository(session)
    existing_user = user_repository.get_by_email(normalized_email)

    if existing_user is not None:
        if existing_user.role == UserRole.ADMIN.value:
            return existing_user, "unchanged"
        existing_user.role = UserRole.ADMIN.value
        session.commit()
        return existing_user, "promoted"

    admin = User(
        name=request.name,
        email=normalized_email,
        hashed_password=hash_password(request.password),
        role=UserRole.ADMIN.value,
    )
    user_repository.add(admin)
    session.commit()
    return admin, "created"
