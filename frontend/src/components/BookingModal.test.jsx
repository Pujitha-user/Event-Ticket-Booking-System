import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { apiRequest } from "../api/client.js";
import { BookingModal } from "./BookingModal.jsx";

vi.mock("../api/client.js", () => ({ apiRequest: vi.fn() }));

const event = {
  id: 7,
  name: "Night Concert",
  venue: "Grand Hall",
  ticket_price: 25,
  seats_available: 2,
};

describe("BookingModal", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("keeps the ticket count within capacity and updates the total", () => {
    render(<BookingModal event={event} onClose={vi.fn()} onBooked={vi.fn()} />);

    fireEvent.click(screen.getByRole("button", { name: "Increase tickets" }));

    expect(screen.getByLabelText("Tickets")).toHaveValue(2);
    expect(screen.getByText(/₹50/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Increase tickets" })).toBeDisabled();
  });

  it("closes and refreshes after a successful booking", async () => {
    const onClose = vi.fn();
    const onBooked = vi.fn();
    apiRequest.mockResolvedValue({ id: 10 });
    render(<BookingModal event={event} onClose={onClose} onBooked={onBooked} />);

    fireEvent.click(screen.getByRole("button", { name: "Confirm booking" }));

    await waitFor(() => {
      expect(onClose).toHaveBeenCalledOnce();
      expect(onBooked).toHaveBeenCalledOnce();
    });
    expect(apiRequest).toHaveBeenCalledWith("/api/events/7/book", {
      method: "POST",
      body: { tickets: 1 },
    });
  });

  it("shows a server conflict and keeps the modal open", async () => {
    const onClose = vi.fn();
    apiRequest.mockRejectedValue({ status: 409, message: "Not enough seats are available." });
    render(<BookingModal event={event} onClose={onClose} onBooked={vi.fn()} />);

    fireEvent.click(screen.getByRole("button", { name: "Confirm booking" }));

    expect(await screen.findByText("Not enough seats are available.")).toBeInTheDocument();
    expect(onClose).not.toHaveBeenCalled();
  });
});
