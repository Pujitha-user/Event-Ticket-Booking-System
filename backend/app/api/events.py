from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.core.dependencies import get_current_user, get_event_service, require_admin
from app.core.exceptions import EventCodeAlreadyExistsError, EventNotFoundError
from app.models.event import Event
from app.models.user import User
from app.schemas.event import (
    EventCreate,
    EventResponse,
    EventSearchParams,
    EventUpdate,
)
from app.services.event_service import EventService


router = APIRouter(prefix="/api/events", tags=["events"])


@router.post(
    "",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_event(
    request: EventCreate,
    event_service: EventService = Depends(get_event_service),
    admin: User = Depends(require_admin),
) -> Event:
    """Create an event as an administrator."""
    try:
        return event_service.create(request)
    except EventCodeAlreadyExistsError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error


@router.get("", response_model=list[EventResponse])
def list_events(
    event_service: EventService = Depends(get_event_service),
    user: User = Depends(get_current_user),
) -> list[Event]:
    """List upcoming events for an authenticated user."""
    return event_service.list_upcoming()


@router.get("/search", response_model=list[EventResponse])
def search_events(
    filters: Annotated[EventSearchParams, Query()],
    event_service: EventService = Depends(get_event_service),
    user: User = Depends(get_current_user),
) -> list[Event]:
    """Search upcoming events for an authenticated user."""
    return event_service.search(filters)


@router.get("/{event_id}", response_model=EventResponse)
def get_event(
    event_id: int,
    event_service: EventService = Depends(get_event_service),
    user: User = Depends(get_current_user),
) -> Event:
    """Return an event to an authenticated user."""
    try:
        return event_service.get(event_id)
    except EventNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error


@router.put("/{event_id}", response_model=EventResponse)
def update_event(
    event_id: int,
    request: EventUpdate,
    event_service: EventService = Depends(get_event_service),
    admin: User = Depends(require_admin),
) -> Event:
    """Update an event as an administrator."""
    try:
        return event_service.update(event_id, request)
    except EventNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except EventCodeAlreadyExistsError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error


@router.delete(
    "/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_event(
    event_id: int,
    event_service: EventService = Depends(get_event_service),
    admin: User = Depends(require_admin),
) -> Response:
    """Delete an event as an administrator."""
    try:
        event_service.delete(event_id)
    except EventNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    return Response(status_code=status.HTTP_204_NO_CONTENT)
