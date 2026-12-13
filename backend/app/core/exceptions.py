class EmailAlreadyRegisteredError(Exception):
    """Raised when an email address is already associated with an account."""


class InvalidCredentialsError(Exception):
    """Raised when login credentials do not match an account."""
