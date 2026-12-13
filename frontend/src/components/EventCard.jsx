import { formatDateTime, formatPrice } from "../utils/format.js";
import { Button } from "./Button.jsx";
import { StatusBadge } from "./StatusBadge.jsx";

export function EventCard({ event, onBook }) {
  const availability = event.has_started
    ? "Started"
    : event.is_sold_out
      ? "Sold out"
      : "Book tickets";
  const disabled = event.has_started || event.is_sold_out;

  return (
    <article className="group flex h-full flex-col overflow-hidden rounded-3xl border border-slate-100 bg-white shadow-sm transition duration-300 hover:-translate-y-1 hover:shadow-xl hover:shadow-indigo-100/70">
      <div className="h-2 bg-gradient-to-r from-indigo-500 via-violet-500 to-fuchsia-400" />
      <div className="flex flex-1 flex-col p-5 sm:p-6">
        <div className="flex items-start justify-between gap-3">
          <StatusBadge value={event.category} />
          <span className="text-xs font-medium text-slate-400">{event.code}</span>
        </div>
        <h2 className="mt-4 text-xl font-bold tracking-tight text-slate-900">{event.name}</h2>
        <p className="mt-1 flex items-center gap-2 text-sm text-slate-500">
          <svg aria-hidden="true" className="size-4 shrink-0" fill="none" viewBox="0 0 24 24">
            <path d="M19 10.2c0 5.2-7 11-7 11s-7-5.8-7-11a7 7 0 1 1 14 0Z" stroke="currentColor" strokeWidth="1.7" />
            <circle cx="12" cy="10" r="2.2" stroke="currentColor" strokeWidth="1.7" />
          </svg>
          {event.venue}
        </p>
        <p className="mt-5 flex items-center gap-2 text-sm font-medium text-slate-700">
          <svg aria-hidden="true" className="size-4 text-indigo-500" fill="none" viewBox="0 0 24 24">
            <rect height="16" rx="3" stroke="currentColor" strokeWidth="1.7" width="17" x="3.5" y="5" />
            <path d="M7.5 3.5v3m9-3v3m-13 4h17" stroke="currentColor" strokeLinecap="round" strokeWidth="1.7" />
          </svg>
          {formatDateTime(event.event_datetime)}
        </p>
        {event.seats_available > 0 && event.seats_available <= 10 && !event.has_started && (
          <p className="mt-3 text-xs font-semibold text-amber-700">Only {event.seats_available} left</p>
        )}
        <div className="mt-auto flex items-end justify-between gap-3 border-t border-slate-100 pt-5">
          <div>
            <p className="text-xs font-medium uppercase tracking-wide text-slate-400">From</p>
            <p className="mt-1 text-xl font-extrabold text-slate-900">{formatPrice(event.ticket_price)}</p>
          </div>
          <Button disabled={disabled} onClick={() => onBook(event)}>{availability}</Button>
        </div>
      </div>
    </article>
  );
}
