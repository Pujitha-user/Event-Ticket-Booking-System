import { useCallback, useEffect, useState } from "react";

import { apiRequest } from "../api/client.js";
import { AddSeatsDialog } from "../components/AddSeatsDialog.jsx";
import { Button } from "../components/Button.jsx";
import { ConfirmDialog } from "../components/ConfirmDialog.jsx";
import { EventFormModal } from "../components/EventFormModal.jsx";
import { StatusBadge } from "../components/StatusBadge.jsx";
import { Toast } from "../components/Toast.jsx";
import { formatDateTime, formatPrice } from "../utils/format.js";

export function AdminPage() {
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);
  const [formEvent, setFormEvent] = useState(undefined);
  const [seatsEvent, setSeatsEvent] = useState(null);
  const [deleteEvent, setDeleteEvent] = useState(null);
  const [deleteError, setDeleteError] = useState("");
  const [deleteLoading, setDeleteLoading] = useState(false);
  const [toast, setToast] = useState("");

  const loadEvents = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      setEvents(await apiRequest("/api/events"));
    } catch (requestError) {
      setError(requestError.message || "Events could not be loaded.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadEvents();
  }, [loadEvents, retry]);

  function saved(message) {
    setFormEvent(undefined);
    setSeatsEvent(null);
    setToast(message);
    setRetry((value) => value + 1);
  }

  async function removeEvent() {
    if (!deleteEvent) return;
    setDeleteLoading(true);
    setDeleteError("");
    try {
      await apiRequest(`/api/events/${deleteEvent.id}`, { method: "DELETE" });
      setDeleteEvent(null);
      setToast("Event deleted.");
      setRetry((value) => value + 1);
    } catch (requestError) {
      setDeleteError(requestError.message || "The event could not be deleted.");
    } finally {
      setDeleteLoading(false);
    }
  }

  return (
    <main className="mx-auto max-w-7xl px-4 pb-16 pt-10 sm:px-6 lg:px-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-indigo-600">Control room</p>
          <h1 className="mt-2 text-3xl font-black tracking-tight text-slate-900 sm:text-4xl">Manage events</h1>
          <p className="mt-2 text-slate-500">Keep the calendar fresh and the good times coming.</p>
        </div>
        <Button onClick={() => setFormEvent(null)}>＋ Add event</Button>
      </div>

      <section className="mt-8 overflow-hidden rounded-3xl border border-slate-100 bg-white shadow-sm">
        {error ? (
          <div className="p-8 text-center">
            <p className="text-sm text-rose-700" role="alert">{error}</p>
            <Button className="mt-4" onClick={() => setRetry((value) => value + 1)}>Try again</Button>
          </div>
        ) : loading ? (
          <div aria-label="Loading events" className="space-y-3 p-6">
            {[1, 2, 3].map((item) => <div aria-hidden="true" className="h-16 animate-pulse rounded-xl bg-slate-100" key={item} />)}
          </div>
        ) : events.length === 0 ? (
          <div className="px-6 py-16 text-center">
            <h2 className="text-xl font-bold text-slate-900">No events to manage yet</h2>
            <p className="mt-2 text-sm text-slate-500">Create your first event to get started.</p>
            <Button className="mt-5" onClick={() => setFormEvent(null)}>Add an event</Button>
          </div>
        ) : (
          <>
            <div className="hidden overflow-x-auto md:block">
              <table className="w-full text-left">
                <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                  <tr>
                    <th className="px-6 py-4 font-bold">Event</th>
                    <th className="px-4 py-4 font-bold">Category</th>
                    <th className="px-4 py-4 font-bold">Date</th>
                    <th className="px-4 py-4 font-bold">Price</th>
                    <th className="px-4 py-4 font-bold">Seats</th>
                    <th className="px-6 py-4 text-right font-bold">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {events.map((event) => (
                    <tr key={event.id}>
                      <td className="px-6 py-4">
                        <p className="font-bold text-slate-900">{event.name}</p>
                        <p className="mt-1 text-xs text-slate-500">{event.code} · {event.venue}</p>
                      </td>
                      <td className="px-4 py-4"><StatusBadge value={event.category} /></td>
                      <td className="whitespace-nowrap px-4 py-4 text-sm text-slate-600">{formatDateTime(event.event_datetime)}</td>
                      <td className="px-4 py-4 text-sm font-semibold text-slate-700">{formatPrice(event.ticket_price)}</td>
                      <td className="px-4 py-4 text-sm text-slate-600">{event.seats_available}</td>
                      <td className="px-6 py-4">
                        <EventActions
                          event={event}
                          onAddSeats={setSeatsEvent}
                          onDelete={(item) => { setDeleteEvent(item); setDeleteError(""); }}
                          onEdit={setFormEvent}
                        />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="space-y-3 p-4 md:hidden">
              {events.map((event) => (
                <article className="rounded-2xl border border-slate-100 p-4" key={event.id}>
                  <div className="flex items-start justify-between gap-3">
                    <div><h2 className="font-bold text-slate-900">{event.name}</h2><p className="mt-1 text-xs text-slate-500">{event.code} · {event.venue}</p></div>
                    <StatusBadge value={event.category} />
                  </div>
                  <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
                    <p className="text-slate-600">{formatDateTime(event.event_datetime)}</p>
                    <p className="text-right font-semibold text-slate-700">{formatPrice(event.ticket_price)}</p>
                    <p className="text-xs text-slate-500">{event.seats_available} seats remaining</p>
                  </div>
                  <EventActions
                    event={event}
                    onAddSeats={setSeatsEvent}
                    onDelete={(item) => { setDeleteEvent(item); setDeleteError(""); }}
                    onEdit={setFormEvent}
                  />
                </article>
              ))}
            </div>
          </>
        )}
      </section>

      <Toast message={toast} onDismiss={() => setToast("")} />
      {formEvent !== undefined && (
        <EventFormModal
          event={formEvent}
          onClose={() => setFormEvent(undefined)}
          onSaved={() => saved(formEvent ? "Event updated." : "Event created.")}
        />
      )}
      {seatsEvent && (
        <AddSeatsDialog
          event={seatsEvent}
          onClose={() => setSeatsEvent(null)}
          onSaved={() => saved("Event capacity updated.")}
        />
      )}
      <ConfirmDialog
        confirmLabel="Delete event"
        error={deleteError}
        loading={deleteLoading}
        message={deleteEvent ? `Delete ${deleteEvent.name}? This action cannot be undone.` : ""}
        onCancel={() => { setDeleteEvent(null); setDeleteError(""); }}
        onConfirm={removeEvent}
        open={Boolean(deleteEvent)}
        title="Delete this event?"
      />
    </main>
  );
}

function EventActions({ event, onEdit, onAddSeats, onDelete }) {
  return (
    <div className="mt-4 flex flex-wrap justify-end gap-1">
      <Button className="min-h-9 px-2.5 text-xs" onClick={() => onEdit(event)} variant="ghost">Edit</Button>
      <Button className="min-h-9 px-2.5 text-xs" onClick={() => onAddSeats(event)} variant="ghost">Add seats</Button>
      <Button className="min-h-9 px-2.5 text-xs text-rose-700 hover:bg-rose-50" onClick={() => onDelete(event)} variant="ghost">Delete</Button>
    </div>
  );
}
