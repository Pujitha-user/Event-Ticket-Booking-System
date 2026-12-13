from collections.abc import Callable
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.core.clock import utcnow
from app.models.event import Event, EventCategory
from test_events import bearer_headers, event_factory, normal_user_token


def add_event(
    factory: Callable[..., Event],
    *,
    code: str,
    name: str,
    venue: str = "Search Test Venue",
    category: EventCategory = EventCategory.CONCERT,
    event_datetime: datetime | None = None,
    ticket_price: Decimal = Decimal("25.00"),
) -> Event:
    """Insert a future event with the requested search attributes."""
    return factory(
        code=code,
        name=name,
        venue=venue,
        category=category,
        event_datetime=event_datetime or utcnow() + timedelta(days=30),
        ticket_price=ticket_price,
    )


def search_events(
    client: TestClient,
    token: str,
    params: dict[str, Any] | None = None,
):
    """Search events with a logged-in user token."""
    return client.get(
        "/api/events/search",
        params=params,
        headers=bearer_headers(token),
    )


def test_search_without_filters_returns_all_upcoming_sorted(
    client: TestClient,
    normal_user_token: str,
    event_factory: Callable[..., Event],
) -> None:
    """An unfiltered search excludes past events and sorts upcoming ones."""
    add_event(
        event_factory,
        code="SEARCH-PAST",
        name="Past Event",
        event_datetime=utcnow() - timedelta(days=1),
    )
    later_event = add_event(
        event_factory,
        code="SEARCH-LATER",
        name="Later Event",
        event_datetime=utcnow() + timedelta(days=5),
    )
    sooner_event = add_event(
        event_factory,
        code="SEARCH-SOONER",
        name="Sooner Event",
        event_datetime=utcnow() + timedelta(days=2),
    )

    response = search_events(client, normal_user_token)

    assert response.status_code == 200
    assert [event["id"] for event in response.json()] == [
        sooner_event.id,
        later_event.id,
    ]


def test_search_name_is_partial_and_case_insensitive(
    client: TestClient,
    normal_user_token: str,
    event_factory: Callable[..., Event],
) -> None:
    """The name filter matches partial text without regard to case."""
    matching = add_event(
        event_factory,
        code="SEARCH-NAME-1",
        name="DevSummit 2027",
    )
    add_event(
        event_factory,
        code="SEARCH-NAME-2",
        name="Community Gathering",
    )

    response = search_events(client, normal_user_token, {"name": "summit"})

    assert response.status_code == 200
    assert [event["id"] for event in response.json()] == [matching.id]


def test_search_venue_is_partial_and_case_insensitive(
    client: TestClient,
    normal_user_token: str,
    event_factory: Callable[..., Event],
) -> None:
    """The venue filter matches partial text without regard to case."""
    matching = add_event(
        event_factory,
        code="SEARCH-VENUE-1",
        name="Venue Match",
        venue="North Convention Center",
    )
    add_event(
        event_factory,
        code="SEARCH-VENUE-2",
        name="Other Venue",
        venue="South Arena",
    )

    response = search_events(client, normal_user_token, {"venue": "convention"})

    assert response.status_code == 200
    assert [event["id"] for event in response.json()] == [matching.id]


def test_search_category_filters_and_rejects_invalid_category(
    client: TestClient,
    normal_user_token: str,
    event_factory: Callable[..., Event],
) -> None:
    """Category search returns matching events and validates category values."""
    matching = add_event(
        event_factory,
        code="SEARCH-CATEGORY-1",
        name="Conference Event",
        category=EventCategory.CONFERENCE,
    )
    add_event(
        event_factory,
        code="SEARCH-CATEGORY-2",
        name="Concert Event",
        category=EventCategory.CONCERT,
    )

    response = search_events(
        client,
        normal_user_token,
        {"category": EventCategory.CONFERENCE.value},
    )
    invalid_response = search_events(
        client,
        normal_user_token,
        {"category": "not-a-category"},
    )

    assert response.status_code == 200
    assert [event["id"] for event in response.json()] == [matching.id]
    assert invalid_response.status_code == 422


def test_search_date_bounds_are_inclusive_and_ordered(
    client: TestClient,
    normal_user_token: str,
    event_factory: Callable[..., Event],
) -> None:
    """Date filters include both boundary dates and reject reversed bounds."""
    start_date = utcnow().date() + timedelta(days=5)
    end_date = start_date + timedelta(days=1)
    before_start = start_date - timedelta(days=1)
    after_end = end_date + timedelta(days=1)

    def at_noon(day: date) -> datetime:
        return datetime(day.year, day.month, day.day, 12, tzinfo=utcnow().tzinfo)

    add_event(
        event_factory,
        code="SEARCH-DATE-BEFORE",
        name="Before Search",
        event_datetime=at_noon(before_start),
    )
    start_event = add_event(
        event_factory,
        code="SEARCH-DATE-START",
        name="Start Date Event",
        event_datetime=at_noon(start_date),
    )
    end_event = add_event(
        event_factory,
        code="SEARCH-DATE-END",
        name="End Date Event",
        event_datetime=at_noon(end_date),
    )
    add_event(
        event_factory,
        code="SEARCH-DATE-AFTER",
        name="After Search",
        event_datetime=at_noon(after_end),
    )

    response = search_events(
        client,
        normal_user_token,
        {
            "date_from": start_date.isoformat(),
            "date_to": end_date.isoformat(),
        },
    )
    reversed_bounds = search_events(
        client,
        normal_user_token,
        {
            "date_from": end_date.isoformat(),
            "date_to": start_date.isoformat(),
        },
    )

    assert response.status_code == 200
    assert [event["id"] for event in response.json()] == [
        start_event.id,
        end_event.id,
    ]
    assert reversed_bounds.status_code == 422


def test_search_price_bounds_are_inclusive_and_validated(
    client: TestClient,
    normal_user_token: str,
    event_factory: Callable[..., Event],
) -> None:
    """Price bounds include their endpoints and reject invalid ranges."""
    min_event = add_event(
        event_factory,
        code="SEARCH-PRICE-MIN",
        name="Minimum Price",
        ticket_price=Decimal("10.00"),
    )
    max_event = add_event(
        event_factory,
        code="SEARCH-PRICE-MAX",
        name="Maximum Price",
        ticket_price=Decimal("20.00"),
    )
    add_event(
        event_factory,
        code="SEARCH-PRICE-OUTSIDE",
        name="Outside Price",
        ticket_price=Decimal("30.00"),
    )

    response = search_events(
        client,
        normal_user_token,
        {"min_price": 10, "max_price": 20},
    )
    reversed_bounds = search_events(
        client,
        normal_user_token,
        {"min_price": 21, "max_price": 20},
    )
    negative_minimum = search_events(
        client,
        normal_user_token,
        {"min_price": -1},
    )
    negative_maximum = search_events(
        client,
        normal_user_token,
        {"max_price": -1},
    )

    assert response.status_code == 200
    assert {event["id"] for event in response.json()} == {
        min_event.id,
        max_event.id,
    }
    assert reversed_bounds.status_code == 422
    assert negative_minimum.status_code == 422
    assert negative_maximum.status_code == 422


def test_search_combines_filters_with_and(
    client: TestClient,
    normal_user_token: str,
    event_factory: Callable[..., Event],
) -> None:
    """Combined search filters only return events matching every filter."""
    target_date = utcnow().date() + timedelta(days=4)
    matching = add_event(
        event_factory,
        code="SEARCH-AND-1",
        name="Dev Summit",
        venue="North Hall",
        category=EventCategory.CONFERENCE,
        event_datetime=datetime(
            target_date.year,
            target_date.month,
            target_date.day,
            12,
            tzinfo=utcnow().tzinfo,
        ),
        ticket_price=Decimal("50.00"),
    )
    add_event(
        event_factory,
        code="SEARCH-AND-2",
        name="Dev Summit",
        venue="South Hall",
        category=EventCategory.CONFERENCE,
        ticket_price=Decimal("50.00"),
    )
    add_event(
        event_factory,
        code="SEARCH-AND-3",
        name="Dev Summit",
        venue="North Hall",
        category=EventCategory.CONCERT,
        ticket_price=Decimal("50.00"),
    )

    response = search_events(
        client,
        normal_user_token,
        {
            "name": "summit",
            "venue": "north",
            "category": EventCategory.CONFERENCE.value,
            "date_from": target_date.isoformat(),
            "date_to": target_date.isoformat(),
            "min_price": 50,
            "max_price": 50,
        },
    )

    assert response.status_code == 200
    assert [event["id"] for event in response.json()] == [matching.id]


def test_search_without_matches_returns_empty_list(
    client: TestClient,
    normal_user_token: str,
    event_factory: Callable[..., Event],
) -> None:
    """A valid search with no matching events returns an empty list."""
    add_event(
        event_factory,
        code="SEARCH-NONE",
        name="Existing Event",
    )

    response = search_events(
        client,
        normal_user_token,
        {"name": "no matching event"},
    )

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize("wildcard", ["%", "_"])
def test_search_name_treats_like_wildcards_literally(
    client: TestClient,
    normal_user_token: str,
    event_factory: Callable[..., Event],
    wildcard: str,
) -> None:
    """Percent and underscore in a name filter are treated literally."""
    add_event(
        event_factory,
        code="SEARCH-WILDCARD-1",
        name="Summit Event",
    )
    add_event(
        event_factory,
        code="SEARCH-WILDCARD-2",
        name="Another Event",
    )

    response = search_events(
        client,
        normal_user_token,
        {"name": wildcard},
    )

    assert response.status_code == 200
    assert response.json() == []


def test_search_requires_authentication(client: TestClient) -> None:
    """Searching without a bearer token returns 401."""
    response = client.get("/api/events/search")

    assert response.status_code == 401


def test_search_route_is_not_captured_as_an_event_id(
    client: TestClient,
    normal_user_token: str,
) -> None:
    """The search path resolves to search rather than the integer ID route."""
    response = search_events(client, normal_user_token)

    assert response.status_code == 200
    assert isinstance(response.json(), list)
