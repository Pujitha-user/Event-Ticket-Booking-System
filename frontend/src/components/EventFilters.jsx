import { Input } from "./Input.jsx";

const categories = ["concert", "conference", "sports", "theatre"];

export function EventFilters({ filters, onChange, onClear }) {
  function change(field, value) {
    onChange((current) => ({ ...current, [field]: value }));
  }

  return (
    <section aria-label="Filter events" className="rounded-3xl border border-slate-100 bg-white p-4 shadow-sm sm:p-5">
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Input label="Search name" onChange={(event) => change("name", event.target.value)} placeholder="Try a festival..." value={filters.name} />
        <Input label="Venue" onChange={(event) => change("venue", event.target.value)} placeholder="City or venue" value={filters.venue} />
        <div>
          <label className="mb-1.5 block text-sm font-medium text-slate-700" htmlFor="event-category">Category</label>
          <select
            className="min-h-11 w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 outline-none focus:border-indigo-400 focus:ring-4 focus:ring-indigo-100"
            id="event-category"
            onChange={(event) => change("category", event.target.value)}
            value={filters.category}
          >
            <option value="">All categories</option>
            {categories.map((category) => <option key={category} value={category}>{category}</option>)}
          </select>
        </div>
        <Input label="From date" onChange={(event) => change("date_from", event.target.value)} type="date" value={filters.date_from} />
        <Input label="To date" onChange={(event) => change("date_to", event.target.value)} type="date" value={filters.date_to} />
        <Input label="Min price" min="0" onChange={(event) => change("min_price", event.target.value)} placeholder="₹" type="number" value={filters.min_price} />
        <Input label="Max price" min="0" onChange={(event) => change("max_price", event.target.value)} placeholder="₹" type="number" value={filters.max_price} />
        <div className="flex items-end">
          <button className="min-h-11 w-full rounded-xl px-3 text-sm font-bold text-indigo-700 transition hover:bg-indigo-50" onClick={onClear} type="button">Clear filters</button>
        </div>
      </div>
    </section>
  );
}
