import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { apiRequest } from "../api/client.js";
import { Button } from "../components/Button.jsx";
import { ConfirmDialog } from "../components/ConfirmDialog.jsx";
import { StatusBadge } from "../components/StatusBadge.jsx";
import { Toast } from "../components/Toast.jsx";
import { formatDateTime, formatPrice } from "../utils/format.js";

export function BookingCard({ booking, onCancel }) {
  const { event } = booking;
  return (
    <article className="rounded-3xl border border-slate-100 bg-white p-5 shadow-sm sm:p-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <StatusBadge value={booking.status} />
            <span className="text-xs font-medium text-slate-400">{event.code}</span>
          </div>
          <h2 className="mt-3 text-xl font-bold text-slate-900">{event.name}</h2>
          <p className="mt-1 text-sm text-slate-500">{event.venue}</p>
        </div>
        <div className="text-right">
          <p className="text-xs font-medium uppercase tracking-wide text-slate-400">Booking total</p>
          <p className="mt-1 text-lg font-extrabold text-slate-900">{formatPrice(booking.total_price)}</p>
        </div>
      </div>
      <div className="mt-5 grid gap-3 border-t border-slate-100 pt-4 text-sm sm:grid-cols-3">
        <div><p className="text-xs text-slate-400">Event date</p><p className="mt-1 font-semibold text-slate-700">{formatDateTime(event.event_datetime)}</p></div>
        <div><p className="text-xs text-slate-400">Tickets</p><p className="mt-1 font-semibold text-slate-700">{booking.tickets}</p></div>
        <div><p className="text-xs text-slate-400">Booked on</p><p className="mt-1 font-semibold text-slate-700">{formatDateTime(booking.booked_at)}</p></div>
      </div>
      {booking.can_cancel && (
        <div className="mt-5 flex justify-end">
          <Button aria-label="Cancel booking" onClick={() => onCancel(booking.id)} variant="secondary">Cancel</Button>
        </div>
      )}
    </article>
  );
}

export function BookingsPage() {
  const [bookings, setBookings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);
  const [pendingBooking, setPendingBooking] = useState(null);
  const [cancelError, setCancelError] = useState("");
  const [cancelLoading, setCancelLoading] = useState(false);
  const [toast, setToast] = useState("");

  const loadBookings = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      setBookings(await apiRequest("/api/bookings/me"));
    } catch (requestError) {
      setError(requestError.message || "Bookings could not be loaded.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadBookings();
  }, [loadBookings, retry]);

  async function cancelBooking() {
    if (!pendingBooking) return;
    setCancelLoading(true);
    setCancelError("");
    try {
      await apiRequest(`/api/bookings/${pendingBooking.id}/cancel`, { method: "POST" });
      setPendingBooking(null);
      setToast("Booking cancelled. Your seats have been returned.");
      setRetry((value) => value + 1);
    } catch (requestError) {
      setCancelError(requestError.message || "This booking could not be cancelled.");
    } finally {
      setCancelLoading(false);
    }
  }

  return (
    <main className="mx-auto max-w-5xl px-4 pb-16 pt-10 sm:px-6 lg:px-8">
      <div className="mb-8">
        <p className="text-sm font-bold uppercase tracking-[0.18em] text-indigo-600">Your plans</p>
        <h1 className="mt-2 text-3xl font-black tracking-tight text-slate-900 sm:text-4xl">My bookings</h1>
        <p className="mt-2 text-slate-500">All your upcoming moments, together in one place.</p>
      </div>

      {error ? (
        <div className="rounded-3xl bg-white p-8 text-center shadow-sm">
          <p className="text-sm text-rose-700" role="alert">{error}</p>
          <Button className="mt-4" onClick={() => setRetry((value) => value + 1)}>Try again</Button>
        </div>
      ) : loading ? (
        <div aria-label="Loading bookings" className="space-y-4">
          {[1, 2].map((item) => <div aria-hidden="true" className="h-52 animate-pulse rounded-3xl bg-white shadow-sm" key={item} />)}
        </div>
      ) : bookings.length === 0 ? (
        <div className="rounded-3xl border border-dashed border-slate-300 bg-white px-6 py-16 text-center">
          <span aria-hidden="true" className="text-4xl">🎟</span>
          <h2 className="mt-4 text-xl font-bold text-slate-900">No bookings yet</h2>
          <p className="mt-2 text-sm text-slate-500">Your next great night is one click away.</p>
          <Link className="mt-6 inline-flex rounded-xl bg-indigo-600 px-5 py-3 text-sm font-bold text-white hover:bg-indigo-700" to="/">Explore events</Link>
        </div>
      ) : (
        <div className="space-y-4">
          {bookings.map((booking) => (
            <BookingCard booking={booking} key={booking.id} onCancel={(id) => {
              setPendingBooking(bookings.find((item) => item.id === id));
              setCancelError("");
            }} />
          ))}
        </div>
      )}

      <Toast message={toast} onDismiss={() => setToast("")} />
      <ConfirmDialog
        confirmLabel="Cancel booking"
        error={cancelError}
        loading={cancelLoading}
        message={pendingBooking ? `Cancel ${pendingBooking.tickets} ticket(s) for ${pendingBooking.event.name}? The seats will be returned to the event.` : ""}
        onCancel={() => {
          setPendingBooking(null);
          setCancelError("");
        }}
        onConfirm={cancelBooking}
        open={Boolean(pendingBooking)}
        title="Cancel this booking?"
      />
    </main>
  );
}
