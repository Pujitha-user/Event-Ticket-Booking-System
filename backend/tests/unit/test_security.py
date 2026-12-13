import secrets
from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.core.config import get_settings
from app.core.security import (
    InvalidTokenError,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_hash_password_returns_bcrypt_hash() -> None:
    """Hashing returns a bcrypt value rather than the original password."""
    plain = "correct horse battery staple"

    hashed = hash_password(plain)

    assert isinstance(hashed, str)
    assert hashed != plain
    assert hashed.startswith("$2b$")


def test_hash_password_uses_a_unique_salt() -> None:
    """Hashing the same password twice produces different salted hashes."""
    plain = "correct horse battery staple"

    first_hash = hash_password(plain)
    second_hash = hash_password(plain)

    assert first_hash != second_hash


def test_verify_password_checks_the_plain_password() -> None:
    """Verification accepts the matching password and rejects a wrong one."""
    hashed = hash_password("correct horse battery staple")

    assert verify_password("correct horse battery staple", hashed) is True
    assert verify_password("wrong password", hashed) is False


@pytest.mark.parametrize("hashed", ["not-a-bcrypt-hash", ""])
def test_verify_password_rejects_malformed_hashes(hashed: str) -> None:
    """Verification returns false for malformed or empty stored hashes."""
    assert verify_password("any password", hashed) is False


def test_hash_password_rejects_passwords_over_72_bytes() -> None:
    """Hashing rejects a multibyte password exceeding bcrypt's byte limit."""
    plain = "é" * 37

    assert len(plain) < 72
    assert len(plain.encode("utf-8")) > 72
    with pytest.raises(ValueError):
        hash_password(plain)


def test_access_token_contains_subject_role_and_expiration() -> None:
    """Created access tokens decode to their subject, role, and expiry."""
    token = create_access_token(subject="42", role="user")

    assert token
    payload = decode_access_token(token)

    assert payload["sub"] == "42"
    assert payload["role"] == "user"
    assert "exp" in payload


def test_default_token_expiry_matches_settings() -> None:
    """Default token expiry follows the configured expiration duration."""
    settings = get_settings()
    before_creation = datetime.now(timezone.utc)

    payload = decode_access_token(create_access_token(subject="42", role="user"))
    actual_expiry = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
    expected_expiry = before_creation + timedelta(
        minutes=settings.access_token_expire_minutes
    )

    assert abs((actual_expiry - expected_expiry).total_seconds()) <= 3


def test_expired_access_token_raises_invalid_token_error() -> None:
    """Decoding a token created with a negative lifetime raises an error."""
    token = create_access_token(
        subject="42",
        role="user",
        expires_delta=timedelta(seconds=-1),
    )

    with pytest.raises(InvalidTokenError):
        decode_access_token(token)


def test_tampered_access_token_raises_invalid_token_error() -> None:
    """Changing the token signature makes it invalid."""
    token = create_access_token(subject="42", role="user")
    header, payload, signature = token.split(".")
    replacement = "A" if signature[0] != "A" else "B"
    tampered_token = f"{header}.{payload}.{replacement}{signature[1:]}"

    with pytest.raises(InvalidTokenError):
        decode_access_token(tampered_token)


def test_token_signed_with_another_secret_is_rejected() -> None:
    """A token signed with a different secret is invalid for this app."""
    settings = get_settings()
    token = jwt.encode(
        {
            "sub": "42",
            "role": "user",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=1),
        },
        secrets.token_urlsafe(32),
        algorithm=settings.jwt_algorithm,
    )

    with pytest.raises(InvalidTokenError):
        decode_access_token(token)


def test_random_string_raises_invalid_token_error() -> None:
    """Decoding a non-JWT string raises the token error."""
    with pytest.raises(InvalidTokenError):
        decode_access_token("not-a-jwt-token")
