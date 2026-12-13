from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import EmailAlreadyRegisteredError, InvalidCredentialsError
from app.core.security import hash_password, verify_password
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository


class AuthService:
    """Business logic for registering and authenticating users."""

    def __init__(self, session: Session) -> None:
        """Create an authentication service for the given session."""
        self.session = session
        self.user_repository = UserRepository(session)

    def register(self, name: str, email: str, password: str) -> User:
        """Create and commit a user account with a normalized email."""
        normalized_email = email.strip().lower()
        if self.user_repository.get_by_email(normalized_email) is not None:
            raise EmailAlreadyRegisteredError("An account with this email already exists.")

        user = User(
            name=name,
            email=normalized_email,
            hashed_password=hash_password(password),
            role=UserRole.USER.value,
        )
        try:
            self.user_repository.add(user)
            self.session.commit()
            self.session.refresh(user)
        except IntegrityError as error:
            self.session.rollback()
            raise EmailAlreadyRegisteredError(
                "An account with this email already exists."
            ) from error
        return user

    def authenticate(self, email: str, password: str) -> User:
        """Return the matching user or raise a generic credentials error."""
        normalized_email = email.strip().lower()
        user = self.user_repository.get_by_email(normalized_email)
        if user is None or not verify_password(password, user.hashed_password):
            raise InvalidCredentialsError("Invalid email or password")
        return user
