from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    field_serializer,
    field_validator,
    model_validator,
)

from app.core.clock import utcnow
from app.models.event import EventCategory


class EventCreate(BaseModel):
    """Validated request data for creating an event."""

    model_config = ConfigDict(extra="ignore")

    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)
    venue: str = Field(min_length=1, max_length=200)
    category: EventCategory
    event_datetime: AwareDatetime
    ticket_price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    seats_available: int = Field(ge=0)

    @field_validator("code", "name", "venue", mode="before")
    @classmethod
    def strip_text_fields(cls, value: Any) -> Any:
        """Trim surrounding whitespace from event text fields."""
        return value.strip() if isinstance(value, str) else value

    @field_validator("event_datetime")
    @classmethod
    def require_future_datetime(cls, value: datetime) -> datetime:
        """Require event datetimes to be in the future."""
        if value <= utcnow():
            raise ValueError("Event datetime must be in the future")
        return value


class EventUpdate(BaseModel):
    """Validated partial update data for an event."""

    model_config = ConfigDict(extra="ignore")

    code: str | None = Field(default=None, min_length=1, max_length=50)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    venue: str | None = Field(default=None, min_length=1, max_length=200)
    category: EventCategory | None = None
    event_datetime: AwareDatetime | None = None
    ticket_price: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=10,
        decimal_places=2,
    )

    @field_validator("code", "name", "venue", mode="before")
    @classmethod
    def strip_text_fields(cls, value: Any) -> Any:
        """Trim surrounding whitespace from event text fields."""
        return value.strip() if isinstance(value, str) else value

    @field_validator("event_datetime")
    @classmethod
    def require_future_datetime(cls, value: datetime | None) -> datetime | None:
        """Require supplied event datetimes to be in the future."""
        if value is not None and value <= utcnow():
            raise ValueError("Event datetime must be in the future")
        return value


class EventSearchParams(BaseModel):
    """Validated optional filters for searching upcoming events."""

    name: str | None = None
    venue: str | None = None
    category: EventCategory | None = None
    date_from: date | None = None
    date_to: date | None = None
    min_price: Decimal | None = Field(default=None, ge=0)
    max_price: Decimal | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_ranges(self) -> "EventSearchParams":
        """Reject reversed date and price bounds."""
        if (
            self.date_from is not None
            and self.date_to is not None
            and self.date_from > self.date_to
        ):
            raise ValueError("date_from must be on or before date_to")
        if (
            self.min_price is not None
            and self.max_price is not None
            and self.min_price > self.max_price
        ):
            raise ValueError("min_price must be less than or equal to max_price")
        return self


class EventResponse(BaseModel):
    """Public event data returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    venue: str
    category: EventCategory
    event_datetime: AwareDatetime
    ticket_price: Decimal
    seats_available: int
    created_at: AwareDatetime
    is_sold_out: bool
    has_started: bool

    @field_serializer("ticket_price", when_used="json")
    def serialize_ticket_price(self, value: Decimal) -> float:
        """Serialize decimal prices as JSON numbers."""
        return float(value)

    @field_serializer("event_datetime", when_used="json")
    def serialize_event_datetime(self, value: datetime) -> str:
        """Serialize event datetimes with an explicit UTC offset."""
        return value.isoformat()
