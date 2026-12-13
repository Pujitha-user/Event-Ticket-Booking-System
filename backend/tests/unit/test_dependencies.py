from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.core.dependencies import require_admin


def test_require_admin_returns_admin_user() -> None:
    """The admin dependency returns the current admin user."""
    user = SimpleNamespace(role="admin")

    assert require_admin(user) is user


def test_require_admin_rejects_regular_user() -> None:
    """The admin dependency rejects a non-admin user with status 403."""
    user = SimpleNamespace(role="user")

    with pytest.raises(HTTPException) as error:
        require_admin(user)

    assert error.value.status_code == 403
