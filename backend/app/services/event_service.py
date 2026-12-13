from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.clock import utcnow
from app.core.exceptions import (
    EventCodeAlreadyExistsError,
    EventHasBookingsError,
    EventNotFoundError,
)
from app.models.event import Event, EventCategory
from app.repositories.booking_repository import BookingRepository
from app.repositories.event_repository import EventRepository
from app.schemas.event import EventCreate, EventSearchParams, EventUpdate


class EventService:
    """Business logic for event creation, retrieval, updates, and deletion."""

    def __init__(self, session: Session) -> None:
        """Create an event service for the given session."""
        self.session = session
        self.event_repository = EventRepository(session)
        self.booking_repository = BookingRepository(session)

    def create(self, event_data: EventCreate) -> Event:
        """Create and commit a uniquely coded event."""
        normalized_code = event_data.code.strip().upper()
        if self.event_repository.get_by_code(normalized_code) is not None:
            raise EventCodeAlreadyExistsError("An event with this code already exists.")

        event = Event(
            code=normalized_code,
            name=event_data.name,
            venue=event_data.venue,
            category=event_data.category.value,
            event_datetime=event_data.event_datetime,
            ticket_price=event_data.ticket_price,
            seats_available=event_data.seats_available,
        )
        try:
            self.event_repository.add(event)
            self.session.commit()
            self.session.refresh(event)
        except IntegrityError as error:
            self.session.rollback()
            raise EventCodeAlreadyExistsError(
                "An event with this code already exists."
            ) from error
        return event

    def list_upcoming(self) -> list[Event]:
        """Return upcoming events in chronological order."""
        return self.event_repository.list_upcoming(utcnow())

    def search(self, filters: EventSearchParams) -> list[Event]:
        """Search upcoming events using the supplied filters."""
        return self.event_repository.search_upcoming(utcnow(), filters)

    def get(self, event_id: int) -> Event:
        """Return an event or raise when it does not exist."""
        event = self.event_repository.get_by_id(event_id)
        if event is None:
            raise EventNotFoundError("Event not found.")
        return event

    def update(self, event_id: int, event_data: EventUpdate) -> Event:
        """Apply and commit supplied updates to an event."""
        event = self.get(event_id)
        changes = event_data.model_dump(exclude_unset=True)

        if "code" in changes:
            normalized_code = changes["code"].strip().upper()
            existing_event = self.event_repository.get_by_code(normalized_code)
            if existing_event is not None and existing_event.id != event.id:
                raise EventCodeAlreadyExistsError(
                    "An event with this code already exists."
                )
            changes["code"] = normalized_code

        if "category" in changes:
            category = changes["category"]
            changes["category"] = (
                category.value if isinstance(category, EventCategory) else category
            )

        for field, value in changes.items():
            setattr(event, field, value)

        try:
            self.session.commit()
            self.session.refresh(event)
        except IntegrityError as error:
            self.session.rollback()
            raise EventCodeAlreadyExistsError(
                "An event with this code already exists."
            ) from error
        return event

    def delete(self, event_id: int) -> None:
        """Delete an event and commit the transaction."""
        event = self.event_repository.get_for_update(event_id)
        if event is None:
            raise EventNotFoundError("Event not found.")
        if self.booking_repository.exists_for_event(event_id):
            raise EventHasBookingsError(
                "Cannot delete an event that has bookings."
            )
        self.event_repository.delete(event)
        self.session.commit()

    def add_seats(self, event_id: int, seats: int) -> Event:
        """Add seats to an event and commit the capacity change."""
        event = self.event_repository.get_for_update(event_id)
        if event is None:
            raise EventNotFoundError("Event not found.")
        event.seats_available += seats
        self.session.commit()
        self.session.refresh(event)
        return event
