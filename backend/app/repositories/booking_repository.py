from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.booking import Booking


class BookingRepository:
    """Database operations for bookings."""

    def __init__(self, session: Session) -> None:
        """Create a repository bound to a database session."""
        self.session = session

    def add(self, booking: Booking) -> Booking:
        """Add and flush a booking without committing the session."""
        self.session.add(booking)
        self.session.flush()
        return booking

    def get_by_id(self, booking_id: int) -> Booking | None:
        """Return a booking by primary key, if present."""
        statement = (
            select(Booking)
            .options(selectinload(Booking.event))
            .where(Booking.id == booking_id)
        )
        return self.session.scalar(statement)

    def list_for_user(self, user_id: int) -> list[Booking]:
        """Return a user's bookings, newest first, with their events loaded."""
        statement = (
            select(Booking)
            .options(selectinload(Booking.event))
            .where(Booking.user_id == user_id)
            .order_by(Booking.booked_at.desc(), Booking.id.desc())
        )
        return list(self.session.scalars(statement))

    def exists_for_event(self, event_id: int) -> bool:
        """Return whether an event has at least one booking."""
        statement = select(Booking.id).where(Booking.event_id == event_id).limit(1)
        return self.session.scalar(statement) is not None
