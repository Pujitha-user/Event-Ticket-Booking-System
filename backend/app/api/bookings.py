from fastapi import APIRouter, Depends, HTTPException, status

from app.core.dependencies import get_booking_service, get_current_user
from app.core.exceptions import (
    BookingAlreadyCancelledError,
    BookingNotFoundError,
    EventAlreadyStartedError,
    EventNotFoundError,
    NotBookingOwnerError,
)
from app.models.booking import Booking
from app.models.user import User
from app.schemas.booking import BookingResponse
from app.services.booking_service import BookingService


router = APIRouter(prefix="/api/bookings", tags=["bookings"])


@router.get("/me", response_model=list[BookingResponse])
def list_my_bookings(
    booking_service: BookingService = Depends(get_booking_service),
    user: User = Depends(get_current_user),
) -> list[Booking]:
    """List bookings belonging to the authenticated user."""
    return booking_service.list_for_user(user.id)


@router.post("/{booking_id}/cancel", response_model=BookingResponse)
def cancel_booking(
    booking_id: int,
    booking_service: BookingService = Depends(get_booking_service),
    user: User = Depends(get_current_user),
) -> Booking:
    """Cancel a booking owned by the authenticated user."""
    try:
        return booking_service.cancel(booking_id, user.id)
    except (BookingNotFoundError, EventNotFoundError) as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except NotBookingOwnerError as error:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(error),
        ) from error
    except (BookingAlreadyCancelledError, EventAlreadyStartedError) as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error
