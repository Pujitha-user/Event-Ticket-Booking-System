class EmailAlreadyRegisteredError(Exception):
    """Raised when an email address is already associated with an account."""


class InvalidCredentialsError(Exception):
    """Raised when login credentials do not match an account."""


class EventNotFoundError(Exception):
    """Raised when an event cannot be found."""


class EventCodeAlreadyExistsError(Exception):
    """Raised when an event code is already in use."""


class InsufficientSeatsError(Exception):
    """Raised when an event has fewer available seats than requested."""


class EventAlreadyStartedError(Exception):
    """Raised when an operation is not allowed after an event starts."""


class BookingNotFoundError(Exception):
    """Raised when a booking cannot be found."""


class NotBookingOwnerError(Exception):
    """Raised when a user attempts to change another user's booking."""


class BookingAlreadyCancelledError(Exception):
    """Raised when an already-cancelled booking is cancelled again."""


class EventHasBookingsError(Exception):
    """Raised when an event with bookings is being deleted."""
