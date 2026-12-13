import { useCallback, useEffect, useState } from "react";

import { apiRequest } from "../api/client.js";
import { BookingModal } from "../components/BookingModal.jsx";
import { EventCard } from "../components/EventCard.jsx";
import { EventFilters } from "../components/EventFilters.jsx";
import { Toast } from "../components/Toast.jsx";

const EMPTY_FILTERS = {
  name: "",
  venue: "",
  category: "",
  date_from: "",
  date_to: "",
  min_price: "",
  max_price: "",
};

function EventSkeleton() {
  return (
    <div aria-hidden="true" className="animate-pulse rounded-3xl border border-slate-100 bg-white p-6">
      <div className="h-5 w-24 rounded-full bg-slate-100" />
      <div className="mt-6 h-7 w-3/4 rounded-lg bg-slate-100" />
      <div className="mt-3 h-4 w-1/2 rounded-lg bg-slate-100" />
      <div className="mt-10 h-12 rounded-xl bg-slate-100" />
    </div>
  );
}

function filterQuery(filters) {
  const query = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => {
    if (value !== "") query.set(key, value);
  });
  return query.toString();
}

export function EventsPage() {
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [events, setEvents] = useState([]);
  const [selectedEvent, setSelectedEvent] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);
  const [toast, setToast] = useState("");

  const loadEvents = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const query = filterQuery(filters);
      const result = await apiRequest(`/api/events/search${query ? `?${query}` : ""}`);
      setEvents(result);
    } catch (requestError) {
      setError(requestError.message || "Events could not be loaded.");
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => {
    const timer = window.setTimeout(loadEvents, 300);
    return () => window.clearTimeout(timer);
  }, [loadEvents, retry]);

  return (
    <main className="mx-auto max-w-7xl px-4 pb-16 pt-8 sm:px-6 lg:px-8">
      <section className="relative isolate overflow-hidden rounded-[2rem] bg-gradient-to-br from-indigo-700 via-violet-700 to-fuchsia-600 px-6 py-10 text-white shadow-xl shadow-indigo-200 sm:px-10 sm:py-14">
        <div className="relative z-10 max-w-2xl">
          <p className="text-xs font-bold uppercase tracking-[0.22em] text-indigo-200">Live a little louder</p>
          <h1 className="mt-4 text-4xl font-black leading-tight tracking-tight sm:text-5xl">Be there when it happens.</h1>
          <p className="mt-4 max-w-xl text-base leading-7 text-indigo-100 sm:text-lg">Find concerts, big ideas, game days, and nights worth remembering.</p>
          <a className="mt-7 inline-flex rounded-xl bg-white px-5 py-3 text-sm font-bold text-indigo-700 shadow-md transition hover:bg-indigo-50" href="#discover">Explore events <span aria-hidden="true" className="ml-2">↓</span></a>
        </div>
        <div aria-hidden="true" className="absolute -right-16 -top-24 size-80 rounded-full border-[32px] border-white/10 sm:size-[30rem]" />
        <div aria-hidden="true" className="absolute -bottom-40 right-1/4 size-80 rounded-full bg-fuchsia-400/20 blur-3xl" />
      </section>

      <section className="mt-10" id="discover">
        <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
          <div>
            <p className="text-sm font-bold uppercase tracking-[0.18em] text-indigo-600">The good stuff</p>
            <h2 className="mt-1 text-2xl font-black tracking-tight text-slate-900 sm:text-3xl">Find your next event</h2>
          </div>
          {!loading && !error && <p className="text-sm text-slate-500">{events.length} {events.length === 1 ? "event" : "events"} to explore</p>}
        </div>
        <EventFilters
          filters={filters}
          onChange={setFilters}
          onClear={() => setFilters({ ...EMPTY_FILTERS })}
        />

        {error ? (
          <div className="mt-8 rounded-3xl border border-rose-100 bg-white p-8 text-center shadow-sm">
            <p className="text-lg font-bold text-slate-900">We couldn’t load events</p>
            <p className="mt-2 text-sm text-rose-700" role="alert">{error}</p>
            <button className="mt-5 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-bold text-white hover:bg-indigo-700" onClick={() => setRetry((value) => value + 1)} type="button">Try again</button>
          </div>
        ) : loading ? (
          <div aria-label="Loading events" className="mt-6 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {Array.from({ length: 6 }, (_, index) => <EventSkeleton key={index} />)}
          </div>
        ) : events.length === 0 ? (
          <div className="mt-6 rounded-3xl border border-dashed border-slate-300 bg-white px-6 py-14 text-center">
            <span aria-hidden="true" className="text-4xl">✦</span>
            <h3 className="mt-4 text-xl font-bold text-slate-900">No events match those filters</h3>
            <p className="mt-2 text-sm text-slate-500">Try changing your search or clearing the filters.</p>
            <button className="mt-5 text-sm font-bold text-indigo-700 hover:text-indigo-900" onClick={() => setFilters({ ...EMPTY_FILTERS })} type="button">Clear filters</button>
          </div>
        ) : (
          <div className="mt-6 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {events.map((event) => (
              <EventCard event={event} key={event.id} onBook={setSelectedEvent} />
            ))}
          </div>
        )}
      </section>

      <Toast message={toast} onDismiss={() => setToast("")} />
      {selectedEvent && (
        <BookingModal
          event={selectedEvent}
          onBooked={() => {
            setToast("Your tickets are booked. See you there!");
            setRetry((value) => value + 1);
          }}
          onClose={() => setSelectedEvent(null)}
        />
      )}
    </main>
  );
}
