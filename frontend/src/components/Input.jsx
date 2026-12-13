import { useId } from "react";

export function Input({ label, error, className = "", ...props }) {
  const generatedId = useId();
  const id = props.id || generatedId;
  const errorId = `${id}-error`;

  return (
    <div className={className}>
      <label className="mb-1.5 block text-sm font-medium text-slate-700" htmlFor={id}>
        {label}
      </label>
      <input
        id={id}
        aria-invalid={Boolean(error)}
        aria-describedby={error ? errorId : undefined}
        className="min-h-11 w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-indigo-400 focus:ring-4 focus:ring-indigo-100 aria-[invalid=true]:border-rose-400"
        {...props}
      />
      {error && <p className="mt-1 text-xs text-rose-700" id={errorId}>{error}</p>}
    </div>
  );
}
