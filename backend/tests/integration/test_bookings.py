from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy.orm import Session

from app.core.clock import utcnow
from app.core.security import decode_access_token
from app.models.event import Event
from test_events import (
    EventFactory,
    admin_token,
    bearer_headers,
    event_factory,
    normal_user_token,
)


_MISSING = object()


@pytest.fixture
def second_user_token(client: TestClient) -> str:
    """Register and log in a second user for ownership checks."""
    email = "booking-second-user@example.com"
    password = "BookingUserPass123!"
    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Second Booking User",
            "email": email,
            "password": password,
        },
    )
    assert registration.status_code == 201

    response = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def _post_booking(
    client: TestClient,
    event_id: int,
    token: str | None,
    body: Any = _MISSING,
) -> Response:
    """Submit a booking request, optionally omitting its body."""
    kwargs: dict[str, Any] = {}
    if token is not None:
        kwargs["headers"] = bearer_headers(token)
    if body is not _MISSING:
        kwargs["json"] = body
    return client.post(f"/api/events/{event_id}/book", **kwargs)


def _insert_booking(
    db_session: Session,
    token: str,
    event: Event,
    *,
    tickets: int = 1,
    status: str | None = None,
    booked_at: datetime | None = None,
    cancelled_at: datetime | None = None,
) -> Any:
    """Insert a booking directly for states not reachable through the API."""
    from app.models.booking import Booking, BookingStatus

    booking = Booking(
        user_id=int(decode_access_token(token)["sub"]),
        event_id=event.id,
        tickets=tickets,
        total_price=event.ticket_price * tickets,
        booked_at=booked_at or utcnow(),
        cancelled_at=cancelled_at,
        status=status or BookingStatus.CONFIRMED.value,
    )
    db_session.add(booking)
    db_session.flush()
    return booking


def _refresh_event(db_session: Session, event: Event) -> int:
    """Refresh and return the event's current available seat count."""
    db_session.refresh(event)
    return event.seats_available


def test_user_can_book_event_and_seats_are_decremented(
    client: TestClient,
    db_session: Session,
    normal_user_token: str,
    event_factory: EventFactory,
) -> None:
    """A valid booking returns its event summary and consumes its seats."""
    event = event_factory(
        code="BOOK-VALID-01",
        ticket_price=Decimal("19.99"),
        seats_available=8,
    )

    response = _post_booking(
        client,
        event.id,
        normal_user_token,
        {"tickets": 3},
    )

    assert response.status_code == 201
    body = response.json()
    assert {"id", "tickets", "total_price", "booked_at", "status", "event", "can_cancel"} <= body.keys()
    assert body["tickets"] == 3
    assert body["total_price"] == 59.97
    assert isinstance(body["total_price"], (int, float))
    assert not isinstance(body["total_price"], bool)
    assert body["booked_at"].endswith("Z") or body["booked_at"].endswith("+00:00")
    assert body["status"] == "confirmed"
    assert body["can_cancel"] is True
    assert {
        "id",
        "code",
        "name",
        "venue",
        "event_datetime",
    } <= body["event"].keys()
    assert body["event"]["id"] == event.id
    assert body["event"]["code"] == event.code
    assert _refresh_event(db_session, event) == 5


def test_booking_total_price_is_fixed_at_booking_time(
    client: TestClient,
    admin_token: str,
    normal_user_token: str,
    event_factory: EventFactory,
) -> None:
    """Changing an event price does not alter an existing booking total."""
    event = event_factory(
        code="BOOK-PRICE-01",
        ticket_price=Decimal("19.99"),
        seats_available=10,
    )
    booking = _post_booking(
        client,
        event.id,
        normal_user_token,
        {"tickets": 3},
    )
    assert booking.status_code == 201
    assert booking.json()["total_price"] == 59.97

    update = client.put(
        f"/api/events/{event.id}",
        json={"ticket_price": 99.00},
        headers=bearer_headers(admin_token),
    )
    bookings = client.get(
        "/api/bookings/me",
        headers=bearer_headers(normal_user_token),
    )

    assert update.status_code == 200
    assert bookings.status_code == 200
    saved_booking = next(
        item for item in bookings.json() if item["id"] == booking.json()["id"]
    )
    assert saved_booking["total_price"] == 59.97


def test_booking_all_remaining_seats_sells_out_event(
    client: TestClient,
    normal_user_token: str,
    event_factory: EventFactory,
) -> None:
    """A user can book the final seats but not exceed the event capacity."""
    event = event_factory(code="BOOK-ALL-01", seats_available=3)

    final_booking = _post_booking(
        client,
        event.id,
        normal_user_token,
        {"tickets": 3},
    )
    extra_booking = _post_booking(
        client,
        event.id,
        normal_user_token,
        {"tickets": 1},
    )

    assert final_booking.status_code == 201
    assert extra_booking.status_code == 409


def test_booking_more_than_available_seats_is_rejected_without_changes(
    client: TestClient,
    db_session: Session,
    normal_user_token: str,
    event_factory: EventFactory,
) -> None:
    """An over-capacity booking returns a clear conflict and preserves seats."""
    event = event_factory(code="BOOK-OVER-01", seats_available=2)

    response = _post_booking(
        client,
        event.id,
        normal_user_token,
        {"tickets": 3},
    )

    assert response.status_code == 409
    detail = response.json()["detail"].lower()
    assert "seat" in detail or "ticket" in detail or "capacity" in detail
    assert _refresh_event(db_session, event) == 2


@pytest.mark.parametrize(
    ("body", "include_body"),
    [
        pytest.param({"tickets": 0}, True, id="zero"),
        pytest.param({"tickets": -1}, True, id="negative"),
        pytest.param({"tickets": 1.5}, True, id="fractional"),
        pytest.param({"tickets": "2"}, True, id="string"),
        pytest.param({"tickets": True}, True, id="boolean"),
        pytest.param({"tickets": None}, True, id="null"),
        pytest.param(_MISSING, False, id="missing-body"),
    ],
)
def test_invalid_ticket_counts_are_rejected_without_changing_seats(
    client: TestClient,
    db_session: Session,
    normal_user_token: str,
    event_factory: EventFactory,
    body: Any,
    include_body: bool,
) -> None:
    """Invalid ticket counts return 422 and leave event capacity unchanged."""
    event = event_factory(code="BOOK-INVALID-01", seats_available=6)
    response = (
        _post_booking(client, event.id, normal_user_token, body)
        if include_body
        else _post_booking(client, event.id, normal_user_token)
    )

    assert response.status_code == 422
    assert _refresh_event(db_session, event) == 6


def test_booking_started_event_is_rejected_without_changing_seats(
    client: TestClient,
    db_session: Session,
    normal_user_token: str,
    event_factory: EventFactory,
) -> None:
    """A booking for a past event returns an event-started conflict."""
    event = event_factory(
        code="BOOK-PAST-01",
        event_datetime=utcnow() - timedelta(days=1),
        seats_available=4,
    )

    response = _post_booking(
        client,
        event.id,
        normal_user_token,
        {"tickets": 1},
    )

    assert response.status_code == 409
    assert "event already started" in response.json()["detail"].lower()
    assert _refresh_event(db_session, event) == 4


def test_booking_requires_authentication_and_existing_event(
    client: TestClient,
    normal_user_token: str,
    event_factory: EventFactory,
) -> None:
    """Booking requires authentication and returns 404 for an unknown event."""
    event = event_factory(code="BOOK-AUTH-01")

    anonymous = _post_booking(client, event.id, None, {"tickets": 1})
    missing = _post_booking(
        client,
        event.id + 1_000_000,
        normal_user_token,
        {"tickets": 1},
    )

    assert anonymous.status_code == 401
    assert missing.status_code == 404


def test_admin_can_add_seats_to_sold_out_event(
    client: TestClient,
    admin_token: str,
    event_factory: EventFactory,
) -> None:
    """An admin can add seats and make a sold-out event available again."""
    event = event_factory(code="ADD-SEATS-01", seats_available=0)

    response = client.post(
        f"/api/events/{event.id}/add-seats",
        json={"seats": 5},
        headers=bearer_headers(admin_token),
    )

    assert response.status_code == 200
    assert response.json()["id"] == event.id
    assert response.json()["seats_available"] == 5
    assert response.json()["is_sold_out"] is False


def test_add_seats_authorization_and_unknown_event(
    client: TestClient,
    admin_token: str,
    normal_user_token: str,
    event_factory: EventFactory,
) -> None:
    """Adding seats requires an admin and reports missing events."""
    event = event_factory(code="ADD-SEATS-AUTH-01", seats_available=4)

    user_response = client.post(
        f"/api/events/{event.id}/add-seats",
        json={"seats": 2},
        headers=bearer_headers(normal_user_token),
    )
    anonymous_response = client.post(
        f"/api/events/{event.id}/add-seats",
        json={"seats": 2},
    )
    missing_response = client.post(
        f"/api/events/{event.id + 1_000_000}/add-seats",
        json={"seats": 2},
        headers=bearer_headers(admin_token),
    )

    assert user_response.status_code == 403
    assert anonymous_response.status_code == 401
    assert missing_response.status_code == 404


@pytest.mark.parametrize(
    ("body", "include_body"),
    [
        pytest.param({"seats": 0}, True, id="zero"),
        pytest.param({"seats": -5}, True, id="negative"),
        pytest.param({"seats": 2.5}, True, id="fractional"),
        pytest.param({"seats": "10"}, True, id="string"),
        pytest.param({"seats": True}, True, id="boolean"),
        pytest.param(_MISSING, False, id="missing-body"),
    ],
)
def test_invalid_add_seat_counts_are_rejected_without_changes(
    client: TestClient,
    db_session: Session,
    admin_token: str,
    event_factory: EventFactory,
    body: Any,
    include_body: bool,
) -> None:
    """Invalid seat additions return 422 and preserve event capacity."""
    event = event_factory(code="ADD-SEATS-INVALID-01", seats_available=4)
    kwargs: dict[str, Any] = {"headers": bearer_headers(admin_token)}
    if include_body:
        kwargs["json"] = body

    response = client.post(f"/api/events/{event.id}/add-seats", **kwargs)

    assert response.status_code == 422
    assert _refresh_event(db_session, event) == 4


def test_bookings_me_returns_only_current_users_newest_first(
    client: TestClient,
    db_session: Session,
    normal_user_token: str,
    second_user_token: str,
    event_factory: EventFactory,
) -> None:
    """The booking list is owner-scoped and sorted newest first."""
    first_event = event_factory(code="BOOK-ME-01")
    second_event = event_factory(code="BOOK-ME-02")
    other_event = event_factory(code="BOOK-ME-OTHER")
    older_time = utcnow() - timedelta(minutes=2)
    newer_time = utcnow() - timedelta(minutes=1)
    older = _insert_booking(
        db_session,
        normal_user_token,
        first_event,
        booked_at=older_time,
    )
    newer = _insert_booking(
        db_session,
        normal_user_token,
        second_event,
        booked_at=newer_time,
    )
    _insert_booking(db_session, second_user_token, other_event)

    response = client.get(
        "/api/bookings/me",
        headers=bearer_headers(normal_user_token),
    )

    assert response.status_code == 200
    body = response.json()
    assert [item["id"] for item in body] == [newer.id, older.id]
    assert all(item["can_cancel"] is True for item in body)
    assert body[0]["event"]["id"] == second_event.id
    assert {
        "id",
        "code",
        "name",
        "venue",
        "event_datetime",
    } <= body[0]["event"].keys()


def test_bookings_me_returns_empty_list_when_user_has_no_bookings(
    client: TestClient,
    normal_user_token: str,
) -> None:
    """A user without bookings receives an empty list."""
    response = client.get(
        "/api/bookings/me",
        headers=bearer_headers(normal_user_token),
    )

    assert response.status_code == 200
    assert response.json() == []


def test_bookings_me_requires_authentication(client: TestClient) -> None:
    """Listing bookings without a token returns 401."""
    response = client.get("/api/bookings/me")

    assert response.status_code == 401


def test_cancelability_is_false_for_cancelled_or_started_bookings(
    client: TestClient,
    db_session: Session,
    normal_user_token: str,
    event_factory: EventFactory,
) -> None:
    """Cancelled and already-started bookings cannot be cancelled."""
    from app.models.booking import BookingStatus

    cancelled_event = event_factory(code="BOOK-CANCELLED-01")
    started_event = event_factory(
        code="BOOK-STARTED-01",
        event_datetime=utcnow() - timedelta(days=1),
    )
    cancelled = _insert_booking(
        db_session,
        normal_user_token,
        cancelled_event,
        status=BookingStatus.CANCELLED.value,
        cancelled_at=utcnow(),
    )
    started = _insert_booking(
        db_session,
        normal_user_token,
        started_event,
    )

    response = client.get(
        "/api/bookings/me",
        headers=bearer_headers(normal_user_token),
    )

    assert response.status_code == 200
    bookings = {item["id"]: item for item in response.json()}
    assert bookings[cancelled.id]["can_cancel"] is False
    assert bookings[started.id]["can_cancel"] is False


def test_booking_owner_can_cancel_and_restore_seats(
    client: TestClient,
    db_session: Session,
    normal_user_token: str,
    event_factory: EventFactory,
) -> None:
    """The owner can cancel a booking and restore its reserved seats."""
    event = event_factory(code="BOOK-CANCEL-01", seats_available=8)
    booking = _post_booking(
        client,
        event.id,
        normal_user_token,
        {"tickets": 3},
    )
    assert booking.status_code == 201

    response = client.post(
        f"/api/bookings/{booking.json()['id']}/cancel",
        headers=bearer_headers(normal_user_token),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"
    assert response.json()["can_cancel"] is False
    assert _refresh_event(db_session, event) == 8


def test_cancelling_booking_twice_does_not_restore_seats_twice(
    client: TestClient,
    db_session: Session,
    normal_user_token: str,
    event_factory: EventFactory,
) -> None:
    """A repeated cancellation conflicts without restoring seats again."""
    event = event_factory(code="BOOK-CANCEL-TWICE-01", seats_available=8)
    booking = _post_booking(
        client,
        event.id,
        normal_user_token,
        {"tickets": 3},
    )
    assert booking.status_code == 201
    booking_id = booking.json()["id"]
    headers = bearer_headers(normal_user_token)

    first = client.post(f"/api/bookings/{booking_id}/cancel", headers=headers)
    after_first = _refresh_event(db_session, event)
    second = client.post(f"/api/bookings/{booking_id}/cancel", headers=headers)

    assert first.status_code == 200
    assert after_first == 8
    assert second.status_code == 409
    assert _refresh_event(db_session, event) == 8


def test_only_booking_owner_can_cancel(
    client: TestClient,
    db_session: Session,
    admin_token: str,
    normal_user_token: str,
    second_user_token: str,
    event_factory: EventFactory,
) -> None:
    """Another user and a non-owning admin cannot cancel the booking."""
    event = event_factory(code="BOOK-CANCEL-OWNER-01", seats_available=8)
    booking = _post_booking(
        client,
        event.id,
        normal_user_token,
        {"tickets": 2},
    )
    assert booking.status_code == 201
    booking_id = booking.json()["id"]

    other_user = client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers=bearer_headers(second_user_token),
    )
    other_admin = client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers=bearer_headers(admin_token),
    )
    listed = client.get(
        "/api/bookings/me",
        headers=bearer_headers(normal_user_token),
    )

    assert other_user.status_code == 403
    assert other_admin.status_code == 403
    assert listed.status_code == 200
    assert listed.json()[0]["status"] == "confirmed"
    assert _refresh_event(db_session, event) == 6


def test_started_event_booking_cannot_be_cancelled(
    client: TestClient,
    db_session: Session,
    normal_user_token: str,
    event_factory: EventFactory,
) -> None:
    """A booking for an event that started cannot be cancelled."""
    from app.models.booking import BookingStatus

    event = event_factory(
        code="BOOK-CANCEL-STARTED-01",
        event_datetime=utcnow() - timedelta(days=1),
        seats_available=5,
    )
    booking = _insert_booking(db_session, normal_user_token, event)

    response = client.post(
        f"/api/bookings/{booking.id}/cancel",
        headers=bearer_headers(normal_user_token),
    )

    assert response.status_code == 409
    assert "started" in response.json()["detail"].lower()
    assert _refresh_event(db_session, event) == 5
    assert booking.status == BookingStatus.CONFIRMED.value


def test_cancel_booking_requires_authentication_and_existing_booking(
    client: TestClient,
    normal_user_token: str,
    event_factory: EventFactory,
) -> None:
    """Cancelling requires authentication and reports unknown bookings."""
    event = event_factory(code="BOOK-CANCEL-AUTH-01")
    booking = _post_booking(
        client,
        event.id,
        normal_user_token,
        {"tickets": 1},
    )
    assert booking.status_code == 201

    anonymous = client.post(f"/api/bookings/{booking.json()['id']}/cancel")
    missing = client.post(
        f"/api/bookings/{booking.json()['id'] + 1_000_000}/cancel",
        headers=bearer_headers(normal_user_token),
    )

    assert anonymous.status_code == 401
    assert missing.status_code == 404


def test_event_with_booking_cannot_be_deleted(
    client: TestClient,
    admin_token: str,
    normal_user_token: str,
    event_factory: EventFactory,
) -> None:
    """An event with a booking is preserved when deletion is rejected."""
    event = event_factory(code="BOOK-DELETE-01")
    booking = _post_booking(
        client,
        event.id,
        normal_user_token,
        {"tickets": 1},
    )
    assert booking.status_code == 201

    response = client.delete(
        f"/api/events/{event.id}",
        headers=bearer_headers(admin_token),
    )
    get_event = client.get(
        f"/api/events/{event.id}",
        headers=bearer_headers(normal_user_token),
    )

    assert response.status_code == 409
    detail = response.json()["detail"].lower()
    assert "booking" in detail or "reservation" in detail
    assert get_event.status_code == 200


def test_only_first_sequential_booking_can_take_last_seat(
    client: TestClient,
    db_session: Session,
    normal_user_token: str,
    second_user_token: str,
    event_factory: EventFactory,
) -> None:
    """Sequential requests for the last seat never make capacity negative."""
    event = event_factory(code="BOOK-LAST-SEAT-01", seats_available=1)
    responses = [
        _post_booking(client, event.id, normal_user_token, {"tickets": 1}),
        _post_booking(client, event.id, second_user_token, {"tickets": 1}),
        _post_booking(client, event.id, normal_user_token, {"tickets": 1}),
    ]

    assert [response.status_code for response in responses] == [201, 409, 409]
    assert _refresh_event(db_session, event) == 0
