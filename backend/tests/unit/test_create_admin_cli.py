from collections.abc import Mapping

import pytest

from app.scripts.create_admin import resolve_password


def test_resolve_password_prefers_nonempty_environment_value() -> None:
    """A non-empty environment password is returned without prompting."""

    def unexpected_prompt() -> str:
        raise AssertionError("Prompt should not be called")

    assert (
        resolve_password(
            {"ADMIN_PASSWORD": "EnvironmentPass123!"},
            unexpected_prompt,
        )
        == "EnvironmentPass123!"
    )


@pytest.mark.parametrize(
    "env",
    [
        pytest.param({}, id="missing-environment-value"),
        pytest.param({"ADMIN_PASSWORD": ""}, id="empty-environment-value"),
    ],
)
def test_resolve_password_falls_back_to_prompt(
    env: Mapping[str, str],
) -> None:
    """A missing or empty environment password falls back to the prompt."""
    prompt_calls: list[bool] = []

    def prompt() -> str:
        prompt_calls.append(True)
        return "PromptPass123!"

    assert resolve_password(env, prompt) == "PromptPass123!"
    assert prompt_calls == [True]


def test_resolve_password_rejects_empty_final_password() -> None:
    """An empty password after prompting raises ValueError."""

    def prompt() -> str:
        return ""

    with pytest.raises(ValueError):
        resolve_password({}, prompt)
