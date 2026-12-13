from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.event import Event, EventCategory
from app.models.types import UTCDateTime


def _event(event_datetime: datetime, code: str) -> Event:
    """Create an event row for datetime persistence checks."""
    return Event(
        code=code,
        name="UTC Test Event",
        venue="Test Venue",
        category=EventCategory.CONCERT,
        event_datetime=event_datetime,
        ticket_price=Decimal("25.00"),
        seats_available=10,
    )


def test_non_utc_datetime_round_trips_as_the_same_utc_instant(
    db_session: Session,
) -> None:
    """A non-UTC datetime is persisted and returned as aware UTC."""
    local_datetime = datetime(
        2030,
        6,
        1,
        12,
        30,
        tzinfo=timezone(timedelta(hours=5, minutes=30)),
    )
    expected_utc = local_datetime.astimezone(timezone.utc)
    event = _event(local_datetime, "UTC-ROUND-TRIP")

    assert isinstance(Event.__table__.c.event_datetime.type, UTCDateTime)
    db_session.add(event)
    db_session.flush()
    db_session.expire(event, ["event_datetime"])
    db_session.refresh(event, attribute_names=["event_datetime"])

    assert event.event_datetime == expected_utc
    assert event.event_datetime.tzinfo is not None
    assert event.event_datetime.utcoffset() == timedelta(0)


def test_refreshed_event_datetime_remains_timezone_aware(
    db_session: Session,
) -> None:
    """Refreshing an event datetime from the database restores UTC awareness."""
    event = _event(datetime(2030, 6, 1, 12, tzinfo=timezone.utc), "UTC-REFRESH")
    db_session.add(event)
    db_session.flush()

    db_session.expire(event, ["event_datetime"])
    db_session.refresh(event, attribute_names=["event_datetime"])

    assert event.event_datetime.tzinfo is not None
    assert event.event_datetime.utcoffset() == timedelta(0)
