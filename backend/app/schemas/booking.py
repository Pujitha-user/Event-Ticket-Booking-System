from datetime import datetime, timezone
from decimal import Decimal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StrictInt
from pydantic import computed_field, field_serializer

from app.core.clock import utcnow
from app.models.booking import BookingStatus


class BookRequest(BaseModel):
    """Validated request data for booking event tickets."""

    tickets: StrictInt = Field(ge=1)


class AddSeatsRequest(BaseModel):
    """Validated request data for adding event capacity."""

    seats: StrictInt = Field(ge=1)


class EventSummary(BaseModel):
    """Public event details included with a booking."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    venue: str
    event_datetime: AwareDatetime

    @field_serializer("event_datetime", when_used="json")
    def serialize_event_datetime(self, value: datetime) -> str:
        """Serialize event datetimes with an explicit UTC offset."""
        return value.astimezone(timezone.utc).isoformat()


class BookingResponse(BaseModel):
    """Public booking data returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    tickets: int
    total_price: Decimal
    booked_at: AwareDatetime
    cancelled_at: AwareDatetime | None
    status: BookingStatus
    event: EventSummary

    @computed_field
    @property
    def can_cancel(self) -> bool:
        """Return whether this confirmed booking can still be cancelled."""
        return (
            self.status == BookingStatus.CONFIRMED
            and self.event.event_datetime > utcnow()
        )

    @field_serializer("total_price", when_used="json")
    def serialize_total_price(self, value: Decimal) -> float:
        """Serialize decimal totals as JSON numbers."""
        return float(value)

    @field_serializer("booked_at", "cancelled_at", when_used="json")
    def serialize_booking_datetime(self, value: datetime | None) -> str | None:
        """Serialize booking timestamps with an explicit UTC offset."""
        if value is None:
            return None
        return value.astimezone(timezone.utc).isoformat()
