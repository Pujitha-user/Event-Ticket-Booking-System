from collections.abc import Callable
from datetime import datetime, timedelta
from decimal import Decimal
from itertools import count
from typing import Any

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.clock import utcnow
from app.core.security import hash_password
from app.models.event import Event, EventCategory
from app.models.user import User, UserRole


ADMIN_EMAIL = "event-admin@example.com"
ADMIN_PASSWORD = "AdminPass123!"
USER_EMAIL = "event-user@example.com"
USER_PASSWORD = "UserPass123!"

EventFactory = Callable[..., Event]


def event_payload(**overrides: Any) -> dict[str, Any]:
    """Build a valid event request body with optional overrides."""
    payload: dict[str, Any] = {
        "code": "TECH-01",
        "name": "Technology Conference",
        "venue": "Main Hall",
        "category": EventCategory.CONFERENCE.value,
        "event_datetime": (utcnow() + timedelta(days=30)).isoformat(),
        "ticket_price": 49.5,
        "seats_available": 100,
    }
    payload.update(overrides)
    return payload


def bearer_headers(token: str) -> dict[str, str]:
    """Build an Authorization header for a bearer token."""
    return {"Authorization": f"Bearer {token}"}


def event_count(session: Session) -> int:
    """Return the number of events in the current test transaction."""
    return session.scalar(select(func.count()).select_from(Event)) or 0


def assert_not_found(response: Response) -> None:
    """Assert a response clearly reports that an event was not found."""
    assert response.status_code == 404
    detail = response.json()["detail"].lower()
    assert "not found" in detail or "does not exist" in detail


@pytest.fixture
def admin_token(client: TestClient, db_session: Session) -> str:
    """Create an admin directly in the database and log in through the API."""
    admin = User(
        name="Event Admin",
        email=ADMIN_EMAIL,
        hashed_password=hash_password(ADMIN_PASSWORD),
        role=UserRole.ADMIN.value,
    )
    db_session.add(admin)
    db_session.commit()

    response = client.post(
        "/api/auth/login",
        json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest.fixture
def normal_user_token(client: TestClient) -> str:
    """Register and log in a normal user through the API."""
    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Event User",
            "email": USER_EMAIL,
            "password": USER_PASSWORD,
        },
    )
    assert registration.status_code == 201

    response = client.post(
        "/api/auth/login",
        json={"email": USER_EMAIL, "password": USER_PASSWORD},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest.fixture
def event_factory(db_session: Session) -> EventFactory:
    """Return a factory that inserts events into the current test session."""
    generated_codes = count(1)

    def create_event(
        *,
        code: str | None = None,
        name: str = "Directly Inserted Event",
        venue: str = "Test Venue",
        category: EventCategory = EventCategory.CONCERT,
        event_datetime: datetime | None = None,
        ticket_price: Decimal = Decimal("25.00"),
        seats_available: int = 50,
    ) -> Event:
        event = Event(
            code=code or f"DIRECT-{next(generated_codes)}",
            name=name,
            venue=venue,
            category=category,
            event_datetime=event_datetime or utcnow() + timedelta(days=30),
            ticket_price=ticket_price,
            seats_available=seats_available,
        )
        db_session.add(event)
        db_session.flush()
        return event

    return create_event


def test_admin_can_create_event_with_public_fields(
    client: TestClient,
    admin_token: str,
) -> None:
    """An admin can create an event with the expected response fields."""
    response = client.post(
        "/api/events",
        json=event_payload(),
        headers=bearer_headers(admin_token),
    )

    assert response.status_code == 201
    body = response.json()
    assert {
        "id",
        "code",
        "name",
        "venue",
        "category",
        "event_datetime",
        "ticket_price",
        "seats_available",
        "is_sold_out",
        "has_started",
    } <= body.keys()
    assert body["category"] == "conference"
    assert isinstance(body["ticket_price"], (int, float))
    assert not isinstance(body["ticket_price"], bool)
    assert body["is_sold_out"] is False
    assert body["has_started"] is False


def test_create_event_normalizes_code(
    client: TestClient,
    admin_token: str,
    db_session: Session,
) -> None:
    """Event codes are trimmed and uppercased before storage."""
    response = client.post(
        "/api/events",
        json=event_payload(code=" tech-01 "),
        headers=bearer_headers(admin_token),
    )

    assert response.status_code == 201
    assert response.json()["code"] == "TECH-01"
    stored_event = db_session.get(Event, response.json()["id"])
    assert stored_event is not None
    assert stored_event.code == "TECH-01"


def test_only_admins_can_create_events(
    client: TestClient,
    normal_user_token: str,
) -> None:
    """Normal users receive 403 and anonymous callers receive 401."""
    body = event_payload()

    user_response = client.post(
        "/api/events",
        json=body,
        headers=bearer_headers(normal_user_token),
    )
    anonymous_response = client.post("/api/events", json=body)

    assert user_response.status_code == 403
    assert anonymous_response.status_code == 401


def test_create_event_rejects_duplicate_code_without_adding_a_row(
    client: TestClient,
    admin_token: str,
    db_session: Session,
) -> None:
    """A case-insensitive duplicate event code returns 409 without insertion."""
    headers = bearer_headers(admin_token)
    first = client.post(
        "/api/events",
        json=event_payload(code="tech-01"),
        headers=headers,
    )
    assert first.status_code == 201
    before_duplicate = event_count(db_session)

    duplicate = client.post(
        "/api/events",
        json=event_payload(code=" TECH-01 "),
        headers=headers,
    )

    assert duplicate.status_code == 409
    detail = duplicate.json()["detail"].lower()
    assert "code" in detail or "already" in detail or "exist" in detail
    assert event_count(db_session) == before_duplicate


@pytest.mark.parametrize(
    "overrides",
    [
        pytest.param({"code": ""}, id="empty-code"),
        pytest.param({"name": ""}, id="empty-name"),
        pytest.param({"venue": ""}, id="empty-venue"),
        pytest.param({"category": "invalid"}, id="invalid-category"),
        pytest.param({"ticket_price": -1}, id="negative-price"),
        pytest.param({"seats_available": -1}, id="negative-seats"),
        pytest.param(
            {
                "event_datetime": (
                    utcnow() + timedelta(days=30)
                ).replace(tzinfo=None).isoformat()
            },
            id="datetime-without-offset",
        ),
        pytest.param(None, id="missing-fields"),
    ],
)
def test_create_event_rejects_invalid_fields(
    client: TestClient,
    admin_token: str,
    overrides: dict[str, Any] | None,
) -> None:
    """Invalid or missing event fields produce a validation response."""
    body = {} if overrides is None else event_payload(**overrides)

    response = client.post(
        "/api/events",
        json=body,
        headers=bearer_headers(admin_token),
    )

    assert response.status_code == 422


def test_create_event_rejects_past_datetime_with_clear_message(
    client: TestClient,
    admin_token: str,
) -> None:
    """Creating an event in the past returns a clear validation error."""
    response = client.post(
        "/api/events",
        json=event_payload(
            event_datetime=(utcnow() - timedelta(days=1)).isoformat(),
        ),
        headers=bearer_headers(admin_token),
    )

    assert response.status_code == 422
    detail = str(response.json()["detail"]).lower()
    assert "future" in detail or "past" in detail


def test_list_events_shows_only_upcoming_in_datetime_order(
    client: TestClient,
    normal_user_token: str,
    event_factory: EventFactory,
) -> None:
    """A logged-in user sees only future events sorted chronologically."""
    event_factory(
        code="PAST-01",
        event_datetime=utcnow() - timedelta(days=1),
    )
    later_event = event_factory(
        code="LATER-01",
        event_datetime=utcnow() + timedelta(days=5),
    )
    sooner_event = event_factory(
        code="SOONER-01",
        event_datetime=utcnow() + timedelta(days=2),
    )

    response = client.get(
        "/api/events",
        headers=bearer_headers(normal_user_token),
    )

    assert response.status_code == 200
    assert [event["id"] for event in response.json()] == [
        sooner_event.id,
        later_event.id,
    ]


def test_list_events_requires_authentication(client: TestClient) -> None:
    """Listing events without a bearer token returns 401."""
    response = client.get("/api/events")

    assert response.status_code == 401


def test_list_events_includes_sold_out_upcoming_events(
    client: TestClient,
    normal_user_token: str,
    event_factory: EventFactory,
) -> None:
    """A sold-out upcoming event remains in the event listing."""
    sold_out_event = event_factory(
        code="SOLD-OUT-01",
        seats_available=0,
        event_datetime=utcnow() + timedelta(days=2),
    )

    response = client.get(
        "/api/events",
        headers=bearer_headers(normal_user_token),
    )

    assert response.status_code == 200
    listed_event = next(
        event for event in response.json() if event["id"] == sold_out_event.id
    )
    assert listed_event["is_sold_out"] is True


def test_get_event_returns_event_and_unknown_id_is_not_found(
    client: TestClient,
    normal_user_token: str,
    event_factory: EventFactory,
) -> None:
    """Fetching an event works, while an unknown ID returns a clear 404."""
    event = event_factory(code="GET-ONE-01")
    headers = bearer_headers(normal_user_token)

    response = client.get(f"/api/events/{event.id}", headers=headers)
    missing_response = client.get(
        f"/api/events/{event.id + 1_000_000}",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["id"] == event.id
    assert_not_found(missing_response)


def test_admin_can_partially_update_event(
    client: TestClient,
    admin_token: str,
    event_factory: EventFactory,
) -> None:
    """Partial updates change supplied values and preserve all others."""
    event_datetime = utcnow() + timedelta(days=10)
    event = event_factory(
        code="UPDATE-01",
        name="Original Name",
        venue="Original Venue",
        category=EventCategory.CONCERT,
        event_datetime=event_datetime,
        ticket_price=Decimal("30.00"),
        seats_available=25,
    )

    response = client.put(
        f"/api/events/{event.id}",
        json={"name": "Updated Name", "ticket_price": 75.5},
        headers=bearer_headers(admin_token),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Updated Name"
    assert isinstance(body["ticket_price"], (int, float))
    assert body["ticket_price"] == 75.5
    assert body["code"] == "UPDATE-01"
    assert body["venue"] == "Original Venue"
    assert body["category"] == EventCategory.CONCERT.value
    assert datetime.fromisoformat(body["event_datetime"]) == event_datetime
    assert body["seats_available"] == 25


def test_update_event_code_conflict_and_own_code_are_handled(
    client: TestClient,
    admin_token: str,
    event_factory: EventFactory,
) -> None:
    """Code conflicts return 409 but the event's own code remains valid."""
    event = event_factory(code="UPDATE-CODE-01")
    other_event = event_factory(code="UPDATE-CODE-02")
    headers = bearer_headers(admin_token)

    duplicate = client.put(
        f"/api/events/{event.id}",
        json={"code": other_event.code},
        headers=headers,
    )
    own_code = client.put(
        f"/api/events/{event.id}",
        json={"code": event.code.lower()},
        headers=headers,
    )

    assert duplicate.status_code == 409
    detail = duplicate.json()["detail"].lower()
    assert "code" in detail or "already" in detail or "exist" in detail
    assert own_code.status_code == 200
    assert own_code.json()["code"] == event.code


def test_update_event_authorization_and_unknown_id(
    client: TestClient,
    admin_token: str,
    normal_user_token: str,
    event_factory: EventFactory,
) -> None:
    """Updates require an admin token and return 404 for an unknown event."""
    event = event_factory(code="UPDATE-AUTH-01")
    body = {"name": "Another Name"}
    user_response = client.put(
        f"/api/events/{event.id}",
        json=body,
        headers=bearer_headers(normal_user_token),
    )
    anonymous_response = client.put(f"/api/events/{event.id}", json=body)
    missing_response = client.put(
        f"/api/events/{event.id + 1_000_000}",
        json=body,
        headers=bearer_headers(admin_token),
    )

    assert user_response.status_code == 403
    assert anonymous_response.status_code == 401
    assert_not_found(missing_response)


def test_update_event_ignores_seats_available(
    client: TestClient,
    admin_token: str,
    event_factory: EventFactory,
) -> None:
    """The update endpoint ignores attempts to change available seats."""
    event = event_factory(code="UPDATE-SEATS-01", seats_available=25)

    response = client.put(
        f"/api/events/{event.id}",
        json={"seats_available": 0},
        headers=bearer_headers(admin_token),
    )

    assert response.status_code == 200
    assert response.json()["seats_available"] == 25


def test_update_event_rejects_past_datetime(
    client: TestClient,
    admin_token: str,
    event_factory: EventFactory,
) -> None:
    """The update endpoint rejects an event datetime in the past."""
    event = event_factory(code="UPDATE-PAST-01")

    response = client.put(
        f"/api/events/{event.id}",
        json={
            "event_datetime": (utcnow() - timedelta(days=1)).isoformat(),
        },
        headers=bearer_headers(admin_token),
    )

    assert response.status_code == 422
    detail = str(response.json()["detail"]).lower()
    assert "future" in detail or "past" in detail


def test_admin_can_delete_event(
    client: TestClient,
    admin_token: str,
    event_factory: EventFactory,
) -> None:
    """An admin can delete an event and it is no longer retrievable."""
    event = event_factory(code="DELETE-01")
    headers = bearer_headers(admin_token)

    response = client.delete(f"/api/events/{event.id}", headers=headers)
    missing_response = client.get(f"/api/events/{event.id}", headers=headers)

    assert response.status_code == 204
    assert_not_found(missing_response)


def test_delete_event_authorization_and_unknown_id(
    client: TestClient,
    admin_token: str,
    normal_user_token: str,
    event_factory: EventFactory,
) -> None:
    """Deletion requires an admin token and reports unknown events."""
    event = event_factory(code="DELETE-AUTH-01")
    user_response = client.delete(
        f"/api/events/{event.id}",
        headers=bearer_headers(normal_user_token),
    )
    anonymous_response = client.delete(f"/api/events/{event.id}")
    missing_response = client.delete(
        f"/api/events/{event.id + 1_000_000}",
        headers=bearer_headers(admin_token),
    )

    assert user_response.status_code == 403
    assert anonymous_response.status_code == 401
    assert_not_found(missing_response)
