from sqlalchemy.orm import Session

from app.core.clock import utcnow
from app.core.exceptions import (
    BookingAlreadyCancelledError,
    BookingNotFoundError,
    EventAlreadyStartedError,
    EventNotFoundError,
    InsufficientSeatsError,
    NotBookingOwnerError,
)
from app.models.booking import Booking, BookingStatus
from app.repositories.booking_repository import BookingRepository
from app.repositories.event_repository import EventRepository


class BookingService:
    """Business logic for booking and cancelling event tickets."""

    def __init__(self, session: Session) -> None:
        """Create a booking service for the given session."""
        self.session = session
        self.booking_repository = BookingRepository(session)
        self.event_repository = EventRepository(session)

    def book(self, user_id: int, event_id: int, tickets: int) -> Booking:
        """Reserve seats and create a booking at the current event price."""
        event = self.event_repository.get_for_update(event_id)
        if event is None:
            raise EventNotFoundError("Event not found.")
        if event.has_started:
            raise EventAlreadyStartedError("The event already started.")
        if tickets > event.seats_available:
            raise InsufficientSeatsError("Not enough seats are available.")

        booking = Booking(
            user_id=user_id,
            event_id=event_id,
            tickets=tickets,
            total_price=event.ticket_price * tickets,
            status=BookingStatus.CONFIRMED.value,
        )
        event.seats_available -= tickets
        self.booking_repository.add(booking)
        self.session.commit()
        self.session.refresh(booking)
        return booking

    def list_for_user(self, user_id: int) -> list[Booking]:
        """Return all bookings belonging to a user, newest first."""
        return self.booking_repository.list_for_user(user_id)

    def cancel(self, booking_id: int, user_id: int) -> Booking:
        """Cancel an owned booking and return its tickets if the event is upcoming."""
        booking = self.booking_repository.get_by_id(booking_id)
        if booking is None:
            raise BookingNotFoundError("Booking not found.")
        if booking.user_id != user_id:
            raise NotBookingOwnerError("You do not own this booking.")

        event = self.event_repository.get_for_update(booking.event_id)
        if event is None:
            raise EventNotFoundError("Event not found.")

        self.session.refresh(booking, with_for_update=True)
        if booking.status == BookingStatus.CANCELLED.value:
            raise BookingAlreadyCancelledError("Booking is already cancelled.")
        if event.has_started:
            raise EventAlreadyStartedError(
                "Cannot cancel a booking after the event has started."
            )

        booking.status = BookingStatus.CANCELLED.value
        booking.cancelled_at = utcnow()
        event.seats_available += booking.tickets
        self.session.commit()
        self.session.refresh(booking)
        return booking
