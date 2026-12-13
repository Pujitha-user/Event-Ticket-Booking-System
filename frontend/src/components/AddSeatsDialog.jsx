import { useState } from "react";

import { apiRequest } from "../api/client.js";
import { Button } from "./Button.jsx";
import { Input } from "./Input.jsx";

export function AddSeatsDialog({ event, onClose, onSaved }) {
  const [seats, setSeats] = useState("1");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(formEvent) {
    formEvent.preventDefault();
    const count = Number(seats);
    if (!Number.isInteger(count) || count < 1) {
      setError("Enter a positive whole number of seats.");
      return;
    }
    setError("");
    setLoading(true);
    try {
      await apiRequest(`/api/events/${event.id}/add-seats`, {
        method: "POST",
        body: { seats: count },
      });
      onSaved();
    } catch (requestError) {
      setError(requestError.message || "Seats could not be added.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-slate-950/55 p-4 backdrop-blur-sm">
      <section aria-labelledby="add-seats-title" aria-modal="true" className="w-full max-w-md rounded-3xl bg-white p-6 shadow-2xl" role="dialog">
        <h2 className="text-xl font-black text-slate-900" id="add-seats-title">Add seats</h2>
        <p className="mt-2 text-sm text-slate-500">Increase capacity for {event.name}.</p>
        <form className="mt-5" noValidate onSubmit={submit}>
          <Input error={error} label="Number of seats" min="1" onChange={(change) => setSeats(change.target.value)} step="1" type="number" value={seats} />
          <div className="mt-6 flex justify-end gap-3">
            <Button onClick={onClose} variant="secondary">Cancel</Button>
            <Button loading={loading} type="submit">Add seats</Button>
          </div>
        </form>
      </section>
    </div>
  );
}
