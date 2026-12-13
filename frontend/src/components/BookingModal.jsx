import { useState } from "react";

import { apiRequest } from "../api/client.js";
import { formatPrice } from "../utils/format.js";
import { Button } from "./Button.jsx";

export function BookingModal({ event, onClose, onBooked }) {
  const [tickets, setTickets] = useState(1);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const maxTickets = Math.max(1, event.seats_available);

  async function submit(eventObject) {
    eventObject.preventDefault();
    setError("");
    setLoading(true);
    try {
      const booking = await apiRequest(`/api/events/${event.id}/book`, {
        method: "POST",
        body: { tickets },
      });
      onBooked?.(booking);
      onClose();
    } catch (requestError) {
      setError(requestError.message || "Booking could not be completed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-slate-950/55 p-4 backdrop-blur-sm">
      <section
        aria-labelledby="booking-title"
        aria-modal="true"
        className="w-full max-w-lg rounded-3xl bg-white p-6 shadow-2xl sm:p-8"
        role="dialog"
      >
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-indigo-600">Reserve your seats</p>
            <h2 className="mt-2 text-2xl font-extrabold text-slate-900" id="booking-title">{event.name}</h2>
            <p className="mt-1 text-sm text-slate-500">{event.venue}</p>
          </div>
          <button aria-label="Close booking dialog" className="rounded-xl p-2 text-slate-400 hover:bg-slate-100 hover:text-slate-700" onClick={onClose} type="button">×</button>
        </div>
        <form className="mt-7" onSubmit={submit}>
          <div className="flex items-center justify-between rounded-2xl bg-slate-50 p-4">
            <label className="text-sm font-semibold text-slate-700" htmlFor="booking-tickets">Tickets</label>
            <div className="flex items-center gap-3">
              <button
                aria-label="Decrease tickets"
                className="grid size-10 place-items-center rounded-xl border border-slate-200 bg-white text-lg font-bold text-slate-700 disabled:opacity-40"
                disabled={tickets <= 1}
                onClick={() => setTickets((count) => Math.max(1, count - 1))}
                type="button"
              >
                −
              </button>
              <input
                className="w-12 bg-transparent text-center font-bold text-slate-900 outline-none"
                id="booking-tickets"
                max={maxTickets}
                min="1"
                onChange={(change) => {
                  const value = Number(change.target.value);
                  if (Number.isInteger(value)) setTickets(Math.min(maxTickets, Math.max(1, value)));
                }}
                type="number"
                value={tickets}
              />
              <button
                aria-label="Increase tickets"
                className="grid size-10 place-items-center rounded-xl border border-slate-200 bg-white text-lg font-bold text-slate-700 disabled:opacity-40"
                disabled={tickets >= maxTickets}
                onClick={() => setTickets((count) => Math.min(maxTickets, count + 1))}
                type="button"
              >
                +
              </button>
            </div>
          </div>
          <div className="mt-5 flex items-center justify-between border-t border-slate-100 pt-5">
            <span className="text-sm text-slate-500">Total</span>
            <span className="text-2xl font-extrabold text-slate-900">
              {formatPrice(Number(event.ticket_price) * tickets)}
            </span>
          </div>
          {error && <p className="mt-4 rounded-xl bg-rose-50 p-3 text-sm text-rose-700" role="alert">{error}</p>}
          <div className="mt-6 flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
            <Button onClick={onClose} variant="secondary">Keep browsing</Button>
            <Button loading={loading} type="submit">Confirm booking</Button>
          </div>
        </form>
      </section>
    </div>
  );
}
