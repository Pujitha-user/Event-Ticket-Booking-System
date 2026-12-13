import { useEffect, useState } from "react";

import { apiRequest } from "../api/client.js";
import { dateTimeLocalToIso, toDateTimeLocal } from "../utils/format.js";
import { Button } from "./Button.jsx";
import { Input } from "./Input.jsx";

const categories = ["concert", "conference", "sports", "theatre"];

function initialValues(event) {
  const defaultDate = toDateTimeLocal(new Date(Date.now() + 3_600_000).toISOString());
  return {
    code: event?.code || "",
    name: event?.name || "",
    venue: event?.venue || "",
    category: event?.category || "concert",
    event_datetime: event ? toDateTimeLocal(event.event_datetime) : defaultDate,
    ticket_price: event ? String(event.ticket_price) : "",
    seats_available: event ? String(event.seats_available) : "0",
  };
}

export function EventFormModal({ event = null, onClose, onSaved }) {
  const [values, setValues] = useState(() => initialValues(event));
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setValues(initialValues(event));
    setErrors({});
    setServerError("");
  }, [event]);

  function update(field, value) {
    setValues((current) => ({ ...current, [field]: value }));
    setErrors((current) => ({ ...current, [field]: "" }));
    setServerError("");
  }

  function validate() {
    const nextErrors = {};
    for (const field of ["code", "name", "venue"]) {
      if (!values[field].trim()) nextErrors[field] = "This field is required.";
    }
    if (!values.event_datetime || Number.isNaN(new Date(values.event_datetime).getTime())) {
      nextErrors.event_datetime = "Choose a valid date and time.";
    } else if (new Date(values.event_datetime).getTime() <= Date.now()) {
      nextErrors.event_datetime = "Choose a future date and time.";
    }
    const price = Number(values.ticket_price);
    if (!values.ticket_price || !Number.isFinite(price) || price < 0) {
      nextErrors.ticket_price = "Enter a valid non-negative price.";
    }
    if (!event) {
      const seats = Number(values.seats_available);
      if (!Number.isInteger(seats) || seats < 0) {
        nextErrors.seats_available = "Enter a whole number of seats (0 or more).";
      }
    }
    setErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  }

  function requestBody() {
    const body = {};
    const fields = ["code", "name", "venue", "category"];
    for (const field of fields) {
      const value = values[field].trim();
      if (!event || value !== event[field]) body[field] = value;
    }
    const eventDateTime = dateTimeLocalToIso(values.event_datetime);
    if (!event || Date.parse(eventDateTime) !== Date.parse(event.event_datetime)) {
      body.event_datetime = eventDateTime;
    }
    const price = Number(values.ticket_price);
    if (!event || price !== Number(event.ticket_price)) body.ticket_price = price;
    if (!event) body.seats_available = Number(values.seats_available);
    return body;
  }

  async function submit(formEvent) {
    formEvent.preventDefault();
    setServerError("");
    if (!validate()) return;
    setLoading(true);
    try {
      await apiRequest(
        event ? `/api/events/${event.id}` : "/api/events",
        {
          method: event ? "PUT" : "POST",
          body: requestBody(),
        },
      );
      onSaved();
    } catch (requestError) {
      setServerError(requestError.message || "The event could not be saved.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 grid place-items-center overflow-y-auto bg-slate-950/55 p-4 backdrop-blur-sm">
      <section
        aria-labelledby="event-form-title"
        aria-modal="true"
        className="my-auto w-full max-w-2xl rounded-3xl bg-white p-6 shadow-2xl sm:p-8"
        role="dialog"
      >
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-indigo-600">Event details</p>
            <h2 className="mt-2 text-2xl font-black text-slate-900" id="event-form-title">{event ? "Edit event" : "Add an event"}</h2>
          </div>
          <button aria-label="Close event form" className="rounded-xl p-2 text-slate-400 hover:bg-slate-100" onClick={onClose} type="button">×</button>
        </div>
        <form className="mt-6" noValidate onSubmit={submit}>
          {serverError && <p className="mb-4 rounded-xl bg-rose-50 p-3 text-sm text-rose-700" role="alert">{serverError}</p>}
          <div className="grid gap-4 sm:grid-cols-2">
            <Input error={errors.code} label="Event code" onChange={(change) => update("code", change.target.value)} value={values.code} />
            <Input error={errors.name} label="Event name" onChange={(change) => update("name", change.target.value)} value={values.name} />
            <Input error={errors.venue} label="Venue" onChange={(change) => update("venue", change.target.value)} value={values.venue} />
            <div>
              <label className="mb-1.5 block text-sm font-medium text-slate-700" htmlFor="form-category">Category</label>
              <select
                className="min-h-11 w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm focus:border-indigo-400 focus:outline-none focus:ring-4 focus:ring-indigo-100"
                id="form-category"
                onChange={(change) => update("category", change.target.value)}
                value={values.category}
              >
                {categories.map((category) => <option key={category} value={category}>{category}</option>)}
              </select>
            </div>
            <Input error={errors.event_datetime} label="Date and time" onChange={(change) => update("event_datetime", change.target.value)} type="datetime-local" value={values.event_datetime} />
            <Input error={errors.ticket_price} label="Ticket price (INR)" min="0" onChange={(change) => update("ticket_price", change.target.value)} step="0.01" type="number" value={values.ticket_price} />
            {!event && <Input error={errors.seats_available} label="Available seats" min="0" onChange={(change) => update("seats_available", change.target.value)} step="1" type="number" value={values.seats_available} />}
          </div>
          <div className="mt-7 flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
            <Button onClick={onClose} variant="secondary">Cancel</Button>
            <Button loading={loading} type="submit">{event ? "Save changes" : "Create event"}</Button>
          </div>
        </form>
      </section>
    </div>
  );
}
