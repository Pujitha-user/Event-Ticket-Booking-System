import argparse
import getpass
import os
import sys
from collections.abc import Callable, Mapping

from app.core.database import SessionLocal
from app.services.admin_service import create_or_promote_admin


def resolve_password(
    env: Mapping[str, str],
    prompt: Callable[[], str],
) -> str:
    """Resolve the admin password from the environment or an interactive prompt."""
    password = env.get("ADMIN_PASSWORD") or prompt()
    if not password:
        raise ValueError("Admin password must not be empty")
    return password


def main(argv: list[str] | None = None) -> None:
    """Create or promote an administrator from command-line arguments."""
    parser = argparse.ArgumentParser(description="Create or promote an admin user.")
    parser.add_argument("--name", required=True)
    parser.add_argument("--email", required=True)
    arguments = parser.parse_args(argv)

    try:
        password = resolve_password(os.environ, getpass.getpass)
        with SessionLocal() as session:
            user, outcome = create_or_promote_admin(
                session,
                name=arguments.name,
                email=arguments.email,
                password=password,
            )
    except ValueError as error:
        print(f"Error: {error}", file=sys.stderr)
        raise SystemExit(1) from error

    print(f"Admin {outcome}: {user.email}")


if __name__ == "__main__":
    main()
