# Copilot Instructions

- Follow strict TDD: write a failing test first (Red), implement the minimum code to pass (Green), then refactor.
- Use the layered architecture `routers -> services -> repositories -> models`. Business rules belong only in services; keep routers thin.
- Follow SOLID principles, use type hints everywhere, choose meaningful names, and add docstrings to public functions.
- Prefix all API routes with `/api`.
- Return clear JSON error messages with the correct HTTP status codes: 400, 401, 403, 404, 409, or 422.
- Never hardcode secrets; read configuration from environment variables.
- Always hash passwords with bcrypt. Never return password hashes.
- Use pytest and HTTPX for tests, running them against a separate MySQL test database.
- Use Conventional Commits prefixes: `feat:`, `test:`, `fix:`, `refactor:`, `docs:`, or `chore:`.
