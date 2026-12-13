from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User


class UserRepository:
    """Database operations for user records."""

    def __init__(self, session: Session) -> None:
        """Create a repository bound to a database session."""
        self.session = session

    def get_by_id(self, user_id: int) -> User | None:
        """Return a user by primary key, if present."""
        return self.session.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        """Return a user by normalized email, if present."""
        return self.session.scalar(select(User).where(User.email == email))

    def add(self, user: User) -> User:
        """Add and flush a user without committing the session."""
        self.session.add(user)
        self.session.flush()
        return user
