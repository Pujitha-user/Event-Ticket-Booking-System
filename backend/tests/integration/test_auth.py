from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import create_access_token, decode_access_token, verify_password
from app.models.user import User


PASSWORD = "StrongPass123!"


def register_user(
    client: TestClient,
    *,
    name: str = "Alice Example",
    email: str = "alice@example.com",
    password: str = PASSWORD,
    **extra_fields: Any,
) -> Response:
    """Submit a registration request with optional additional fields."""
    body = {"name": name, "email": email, "password": password, **extra_fields}
    return client.post("/api/auth/register", json=body)


def login_token(client: TestClient, *, email: str, password: str = PASSWORD) -> str:
    """Log in and return the access token from the response."""
    response = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def assert_bearer_unauthorized(response: Response) -> None:
    """Assert a protected request returns a Bearer-authenticated 401 response."""
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_register_returns_user_without_password_fields(client: TestClient) -> None:
    """Registration returns the public user fields and excludes password data."""
    response = register_user(client)

    assert response.status_code == 201
    body = response.json()
    assert {"id", "name", "email", "role", "created_at"} <= body.keys()
    assert body["role"] == "user"
    assert "password" not in body
    assert "hashed_password" not in body


def test_register_normalizes_email(client: TestClient) -> None:
    """Registration trims and lowercases the email address."""
    response = register_user(client, email="  Alice@Example.COM ")

    assert response.status_code == 201
    assert response.json()["email"] == "alice@example.com"


def test_register_rejects_duplicate_email_case_insensitively(
    client: TestClient,
) -> None:
    """Registering an existing email with different casing returns a conflict."""
    assert register_user(client).status_code == 201

    response = register_user(client, email="ALICE@EXAMPLE.COM")

    assert response.status_code == 409
    assert isinstance(response.json()["detail"], str)
    assert response.json()["detail"]


def test_register_rejects_invalid_email(client: TestClient) -> None:
    """Registration rejects an invalid email address."""
    response = register_user(client, email="not-an-email")

    assert response.status_code == 422


def test_register_rejects_short_password(client: TestClient) -> None:
    """Registration rejects passwords shorter than eight characters."""
    response = register_user(client, password="short")

    assert response.status_code == 422


def test_register_rejects_empty_name(client: TestClient) -> None:
    """Registration rejects an empty name."""
    response = register_user(client, name="")

    assert response.status_code == 422


def test_register_rejects_missing_fields(client: TestClient) -> None:
    """Registration rejects a body missing required fields."""
    response = client.post(
        "/api/auth/register",
        json={"email": "missing@example.com"},
    )

    assert response.status_code == 422


def test_register_stores_a_hashed_password(
    client: TestClient,
    db_session: Session,
) -> None:
    """Registration stores a verifiable hash instead of the plaintext password."""
    response = register_user(client)
    assert response.status_code == 201

    user = db_session.scalar(select(User).where(User.email == "alice@example.com"))

    assert user is not None
    assert user.hashed_password != PASSWORD
    assert verify_password(PASSWORD, user.hashed_password) is True


def test_register_does_not_allow_role_escalation(client: TestClient) -> None:
    """A submitted admin role does not change the default user role."""
    response = register_user(client, role="admin")

    assert response.status_code == 201
    assert response.json()["role"] == "user"


def test_login_returns_bearer_token_for_valid_credentials(
    client: TestClient,
) -> None:
    """Valid credentials return a bearer token with the user's claims."""
    registration = register_user(client)
    assert registration.status_code == 201
    user_id = registration.json()["id"]

    response = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": PASSWORD},
    )

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"access_token", "token_type"}
    assert isinstance(body["access_token"], str)
    assert body["access_token"]
    assert body["token_type"] == "bearer"
    payload = decode_access_token(body["access_token"])
    assert payload["sub"] == str(user_id)
    assert payload["role"] == registration.json()["role"]


def test_login_uses_same_error_for_wrong_password_and_unknown_email(
    client: TestClient,
) -> None:
    """Wrong passwords and unknown emails return the same unauthorized detail."""
    assert register_user(client).status_code == 201

    wrong_password = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "WrongPass123!"},
    )
    unknown_email = client.post(
        "/api/auth/login",
        json={"email": "unknown@example.com", "password": PASSWORD},
    )

    assert wrong_password.status_code == 401
    assert unknown_email.status_code == 401
    assert wrong_password.json()["detail"] == unknown_email.json()["detail"]


def test_login_email_is_case_insensitive(client: TestClient) -> None:
    """Login finds an account when the email casing differs."""
    assert register_user(client).status_code == 201

    response = client.post(
        "/api/auth/login",
        json={"email": "ALICE@EXAMPLE.COM", "password": PASSWORD},
    )

    assert response.status_code == 200


def test_get_current_user_returns_public_user_for_valid_token(
    client: TestClient,
) -> None:
    """A valid bearer token returns the current user without password fields."""
    registration = register_user(client)
    assert registration.status_code == 201
    token = login_token(client, email="alice@example.com")

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == registration.json()["id"]
    assert body["role"] == registration.json()["role"]
    assert "password" not in body
    assert "hashed_password" not in body


def test_get_current_user_requires_authorization_header(
    client: TestClient,
) -> None:
    """A protected request without an authorization header returns a Bearer 401."""
    assert_bearer_unauthorized(client.get("/api/auth/me"))


def test_get_current_user_rejects_garbage_token(client: TestClient) -> None:
    """A protected request with a malformed token returns a Bearer 401."""
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer not-a-jwt-token"},
    )

    assert_bearer_unauthorized(response)


def test_get_current_user_rejects_expired_token(client: TestClient) -> None:
    """A protected request with an expired token returns a Bearer 401."""
    token = create_access_token(
        subject="42",
        role="user",
        expires_delta=timedelta(seconds=-1),
    )

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert_bearer_unauthorized(response)


def test_get_current_user_rejects_token_for_deleted_user(
    client: TestClient,
    db_session: Session,
) -> None:
    """A valid token is rejected after its user has been deleted."""
    registration = register_user(client)
    assert registration.status_code == 201
    token = login_token(client, email="alice@example.com")
    user = db_session.get(User, registration.json()["id"])
    assert user is not None

    db_session.delete(user)
    db_session.commit()
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert_bearer_unauthorized(response)
