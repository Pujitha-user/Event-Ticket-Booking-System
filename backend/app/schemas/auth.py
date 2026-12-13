from datetime import datetime
from typing import Any

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_serializer,
    field_validator,
)

from app.models.user import UserRole


class RegisterRequest(BaseModel):
    """Validated request data for user registration."""

    model_config = ConfigDict(extra="ignore")

    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8)

    @field_validator("name", "email", mode="before")
    @classmethod
    def strip_name_and_email(cls, value: Any) -> Any:
        """Trim surrounding whitespace from names and email addresses."""
        return value.strip() if isinstance(value, str) else value

    @field_validator("password")
    @classmethod
    def limit_password_bytes(cls, password: str) -> str:
        """Reject passwords exceeding bcrypt's 72-byte input limit."""
        if len(password.encode("utf-8")) > 72:
            raise ValueError("Password must not exceed 72 bytes")
        return password


class LoginRequest(BaseModel):
    """Validated request data for user login."""

    email: EmailStr
    password: str

    @field_validator("email", mode="before")
    @classmethod
    def strip_email(cls, value: Any) -> Any:
        """Trim surrounding whitespace from the email address."""
        return value.strip() if isinstance(value, str) else value


class TokenResponse(BaseModel):
    """Bearer access token response."""

    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    """Public user data returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    role: UserRole
    created_at: datetime

    @field_serializer("created_at", when_used="json")
    def serialize_created_at(self, value: datetime) -> str:
        """Serialize user creation timestamps with an explicit UTC offset."""
        return value.isoformat()
