def test_booking_status_has_only_confirmed_and_cancelled_values() -> None:
    """Booking statuses are limited to confirmed and cancelled."""
    from app.models.booking import BookingStatus

    assert {status.value for status in BookingStatus} == {"confirmed", "cancelled"}
    assert len(BookingStatus) == 2
