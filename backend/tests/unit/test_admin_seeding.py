import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models.user import User
from app.services.admin_service import create_or_promote_admin


PASSWORD = "AdminSeedPass123!"


def _user_count(session: Session) -> int:
    """Return the number of users in the current test transaction."""
    return session.scalar(select(func.count()).select_from(User)) or 0


def test_new_email_creates_hashed_admin(
    db_session: Session,
) -> None:
    """A new email creates an admin with a hashed password."""
    user, outcome = create_or_promote_admin(
        db_session,
        name="Seeded Admin",
        email="seeded-admin@example.com",
        password=PASSWORD,
    )

    assert outcome == "created"
    assert user.role == "admin"
    assert user.hashed_password != PASSWORD
    assert verify_password(PASSWORD, user.hashed_password) is True


def test_admin_seeding_normalizes_email(db_session: Session) -> None:
    """The supplied email is trimmed and lowercased before storage."""
    user, outcome = create_or_promote_admin(
        db_session,
        name="Seeded Admin",
        email="  Seeded.Admin@Example.COM  ",
        password=PASSWORD,
    )

    assert outcome == "created"
    assert user.email == "seeded.admin@example.com"


def test_existing_user_is_promoted_without_changing_password(
    db_session: Session,
) -> None:
    """A regular user is promoted without replacing their password hash."""
    existing_hash = hash_password("ExistingUserPass123!")
    existing_user = User(
        name="Existing User",
        email="promote@example.com",
        hashed_password=existing_hash,
        role="user",
    )
    db_session.add(existing_user)
    db_session.flush()

    user, outcome = create_or_promote_admin(
        db_session,
        name="New Admin Name",
        email=" PROMOTE@EXAMPLE.COM ",
        password=PASSWORD,
    )

    assert outcome == "promoted"
    assert user.id == existing_user.id
    assert user.role == "admin"
    assert user.hashed_password == existing_hash
    assert _user_count(db_session) == 1


def test_existing_admin_remains_unchanged(db_session: Session) -> None:
    """An existing admin account is returned without changing its data."""
    existing_hash = hash_password("ExistingAdminPass123!")
    existing_admin = User(
        name="Existing Admin",
        email="existing-admin@example.com",
        hashed_password=existing_hash,
        role="admin",
    )
    db_session.add(existing_admin)
    db_session.flush()

    user, outcome = create_or_promote_admin(
        db_session,
        name="Replacement Name",
        email="existing-admin@example.com",
        password=PASSWORD,
    )

    assert outcome == "unchanged"
    assert user.id == existing_admin.id
    assert user.name == "Existing Admin"
    assert user.email == "existing-admin@example.com"
    assert user.role == "admin"
    assert user.hashed_password == existing_hash
    assert _user_count(db_session) == 1


def test_short_password_is_rejected_without_creating_user(
    db_session: Session,
) -> None:
    """A password shorter than eight characters creates no user."""
    before = _user_count(db_session)

    with pytest.raises(ValueError):
        create_or_promote_admin(
            db_session,
            name="Seeded Admin",
            email="short-password@example.com",
            password="short",
        )

    assert _user_count(db_session) == before


def test_password_over_72_bytes_is_rejected_without_creating_user(
    db_session: Session,
) -> None:
    """A multibyte password over bcrypt's byte limit creates no user."""
    password = "é" * 37
    assert len(password.encode("utf-8")) > 72
    before = _user_count(db_session)

    with pytest.raises(ValueError):
        create_or_promote_admin(
            db_session,
            name="Seeded Admin",
            email="long-password@example.com",
            password=password,
        )

    assert _user_count(db_session) == before


@pytest.mark.parametrize(
    ("name", "email"),
    [
        pytest.param("", "empty-name@example.com", id="empty-name"),
        pytest.param("Seeded Admin", "not-an-email", id="invalid-email"),
    ],
)
def test_invalid_name_or_email_is_rejected_without_creating_user(
    db_session: Session,
    name: str,
    email: str,
) -> None:
    """An empty name or invalid email creates no user."""
    before = _user_count(db_session)

    with pytest.raises(ValueError):
        create_or_promote_admin(
            db_session,
            name=name,
            email=email,
            password=PASSWORD,
        )

    assert _user_count(db_session) == before
