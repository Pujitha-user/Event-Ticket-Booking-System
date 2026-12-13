from datetime import datetime
from decimal import Decimal
from enum import Enum

from sqlalchemy import Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.clock import utcnow
from app.models.base import Base
from app.models.types import UTCDateTime


class EventCategory(str, Enum):
    """Categories available for events."""

    CONCERT = "concert"
    CONFERENCE = "conference"
    SPORTS = "sports"
    THEATRE = "theatre"


class Event(Base):
    """A ticketed event."""

    __tablename__ = "events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    venue: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    event_datetime: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        index=True,
        nullable=False,
    )
    ticket_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    seats_available: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        default=utcnow,
        nullable=False,
    )

    @property
    def is_sold_out(self) -> bool:
        """Return whether the event has no seats available."""
        return self.seats_available == 0

    @property
    def has_started(self) -> bool:
        """Return whether the event datetime has passed."""
        return self.event_datetime <= utcnow()
