import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { EventCard } from "./EventCard.jsx";

describe("EventCard booking availability", () => {
  it.each([
    [{ is_sold_out: true, has_started: false }, "Sold out"],
    [{ is_sold_out: false, has_started: true }, "Started"],
  ])("disables booking with the correct label", (state, label) => {
    render(
      <EventCard
        event={{
          id: 1,
          name: "Sample Event",
          venue: "Main Hall",
          category: "concert",
          event_datetime: "2027-01-01T10:00:00+00:00",
          ticket_price: 20,
          seats_available: 0,
          ...state,
        }}
        onBook={vi.fn()}
      />,
    );

    expect(screen.getByRole("button", { name: label })).toBeDisabled();
  });
});
