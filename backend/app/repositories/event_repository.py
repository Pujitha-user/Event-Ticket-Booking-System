from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.event import Event


class EventRepository:
    """Database operations for events."""

    def __init__(self, session: Session) -> None:
        """Create a repository bound to a database session."""
        self.session = session

    def get_by_id(self, event_id: int) -> Event | None:
        """Return an event by primary key, if present."""
        return self.session.get(Event, event_id)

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

    def add(self, event: Event) -> Event:
        """Add and flush an event without committing the session."""
        self.session.add(event)
        self.session.flush()
        return event

    def delete(self, event: Event) -> None:
        """Delete and flush an event without committing the session."""
        self.session.delete(event)
        self.session.flush()
