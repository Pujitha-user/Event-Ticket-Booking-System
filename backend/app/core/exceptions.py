class EmailAlreadyRegisteredError(Exception):
    """Raised when an email address is already associated with an account."""


class InvalidCredentialsError(Exception):
    """Raised when login credentials do not match an account."""


class EventNotFoundError(Exception):
    """Raised when an event cannot be found."""


class EventCodeAlreadyExistsError(Exception):
    """Raised when an event code is already in use."""
