from datetime import datetime, time, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.event import Event
from app.schemas.event import EventSearchParams


def _escape_like(value: str) -> str:
    """Escape SQL LIKE wildcard characters in a literal search term."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class EventRepository:
    """Database operations for events."""

    def __init__(self, session: Session) -> None:
        """Create a repository bound to a database session."""
        self.session = session

    def get_by_id(self, event_id: int) -> Event | None:
        """Return an event by primary key, if present."""
        return self.session.get(Event, event_id)

    def get_for_update(self, event_id: int) -> Event | None:
        """Return and lock an event row for the current transaction."""
        statement = select(Event).where(Event.id == event_id).with_for_update()
        return self.session.scalar(statement)

    def get_by_code(self, code: str) -> Event | None:
        """Return an event by normalized code, if present."""
        return self.session.scalar(select(Event).where(Event.code == code))

    def list_upcoming(self, now: datetime) -> list[Event]:
        """Return events after now, ordered by their scheduled datetime."""
        statement = (
            select(Event)
            .where(Event.event_datetime > now)
            .order_by(Event.event_datetime.asc())
        )
        return list(self.session.scalars(statement))

    def search_upcoming(
        self,
        now: datetime,
        filters: EventSearchParams,
    ) -> list[Event]:
        """Return upcoming events matching all supplied filters."""
        statement = select(Event).where(Event.event_datetime > now)
        if filters.name is not None:
            statement = statement.where(
                Event.name.ilike(f"%{_escape_like(filters.name)}%", escape="\\")
            )
        if filters.venue is not None:
            statement = statement.where(
                Event.venue.ilike(f"%{_escape_like(filters.venue)}%", escape="\\")
            )
        if filters.category is not None:
            statement = statement.where(Event.category == filters.category.value)
        if filters.date_from is not None:
            start = datetime.combine(
                filters.date_from,
                time.min,
                tzinfo=timezone.utc,
            )
            statement = statement.where(Event.event_datetime >= start)
        if filters.date_to is not None:
            end = datetime.combine(
                filters.date_to,
                time.max,
                tzinfo=timezone.utc,
            )
            statement = statement.where(Event.event_datetime <= end)
        if filters.min_price is not None:
            statement = statement.where(Event.ticket_price >= filters.min_price)
        if filters.max_price is not None:
            statement = statement.where(Event.ticket_price <= filters.max_price)
        statement = statement.order_by(Event.event_datetime.asc(), Event.id.asc())
        return list(self.session.scalars(statement))

    def add(self, event: Event) -> Event:
        """Add and flush an event without committing the session."""
        self.session.add(event)
        self.session.flush()
        return event

    def delete(self, event: Event) -> None:
        """Delete and flush an event without committing the session."""
        self.session.delete(event)
        self.session.flush()
