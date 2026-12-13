const statusStyles = {
  confirmed: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  cancelled: "bg-slate-100 text-slate-600 ring-slate-500/20",
  concert: "bg-fuchsia-50 text-fuchsia-700 ring-fuchsia-600/20",
  conference: "bg-indigo-50 text-indigo-700 ring-indigo-600/20",
  sports: "bg-amber-50 text-amber-800 ring-amber-600/20",
  theatre: "bg-cyan-50 text-cyan-800 ring-cyan-600/20",
};

export function StatusBadge({ value, children }) {
  const label = children || value;
  const key = String(value || label || "").toLowerCase();
  return (
    <span className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold capitalize ring-1 ring-inset ${statusStyles[key] || "bg-slate-100 text-slate-700 ring-slate-500/20"}`}>
      {label}
    </span>
  );
}
