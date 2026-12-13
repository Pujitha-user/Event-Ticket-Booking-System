from datetime import datetime, timedelta
from decimal import Decimal

from app.core.clock import utcnow
from app.models.event import Event, EventCategory


def _event(*, seats_available: int, event_datetime: datetime) -> Event:
    """Create an in-memory event for property checks."""
    return Event(
        code="MODEL-TEST",
        name="Model Test Event",
        venue="Test Venue",
        category=EventCategory.CONCERT,
        event_datetime=event_datetime,
        ticket_price=Decimal("20.00"),
        seats_available=seats_available,
    )


def test_is_sold_out_reflects_available_seats() -> None:
    """An event is sold out only when no seats remain."""
    sold_out_event = _event(seats_available=0, event_datetime=utcnow())
    available_event = _event(seats_available=1, event_datetime=utcnow())

    assert sold_out_event.is_sold_out is True
    assert available_event.is_sold_out is False


def test_has_started_reflects_event_datetime() -> None:
    """An event is started only when its scheduled time has passed."""
    past_event = _event(
        seats_available=10,
        event_datetime=utcnow() - timedelta(days=1),
    )
    future_event = _event(
        seats_available=10,
        event_datetime=utcnow() + timedelta(days=1),
    )

    assert past_event.has_started is True
    assert future_event.has_started is False
