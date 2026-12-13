import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { BookingCard } from "./Bookings.jsx";

describe("BookingCard cancellation control", () => {
  it("shows cancel only when the booking can be cancelled", () => {
    const onCancel = vi.fn();
    const base = {
      event: {
        id: 3,
        name: "Evening Show",
        venue: "City Theatre",
        event_datetime: "2027-01-01T18:00:00+00:00",
      },
      tickets: 2,
      total_price: 40,
      booked_at: "2026-12-01T10:00:00+00:00",
      status: "confirmed",
    };

    render(
      <>
        <BookingCard booking={{ ...base, id: 1, can_cancel: false }} onCancel={onCancel} />
        <BookingCard booking={{ ...base, id: 2, can_cancel: true }} onCancel={onCancel} />
      </>,
    );

    const buttons = screen.getAllByRole("button", { name: "Cancel booking" });
    expect(buttons).toHaveLength(1);
    fireEvent.click(buttons[0]);
    expect(onCancel).toHaveBeenCalledWith(2);
  });
});
