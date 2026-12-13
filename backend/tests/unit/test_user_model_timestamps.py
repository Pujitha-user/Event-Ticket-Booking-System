from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.user import User


def register_user(client: TestClient) -> dict[str, object]:
    """Register a user and return the public response body."""
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Timestamp User",
            "email": "timestamp-user@example.com",
            "password": "TimestampPass123!",
        },
    )
    assert response.status_code == 201
    return response.json()


def test_refreshed_user_created_at_is_aware_utc(db_session: Session) -> None:
    """A refreshed user timestamp is timezone-aware UTC."""
    user = User(
        name="Timestamp User",
        email="model-timestamp@example.com",
        hashed_password="test-hash",
        role="user",
    )
    db_session.add(user)
    db_session.flush()
    db_session.expire(user, ["created_at"])
    db_session.refresh(user, attribute_names=["created_at"])

    assert user.created_at.tzinfo is not None
    assert user.created_at.utcoffset() == timedelta(0)


def test_register_response_marks_created_at_as_utc(client: TestClient) -> None:
    """The registration response includes an explicit UTC offset."""
    body = register_user(client)
    created_at = body["created_at"]

    assert isinstance(created_at, str)
    assert created_at.endswith(("Z", "+00:00"))
