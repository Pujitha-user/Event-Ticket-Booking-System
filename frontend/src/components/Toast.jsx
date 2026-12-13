export function Toast({ message, tone = "success", onDismiss }) {
  if (!message) return null;
  const colors = tone === "error"
    ? "border-rose-200 bg-rose-50 text-rose-800"
    : "border-emerald-200 bg-emerald-50 text-emerald-800";

  return (
    <div
      className={`fixed right-4 top-4 z-[70] flex max-w-sm items-center gap-4 rounded-2xl border px-4 py-3 shadow-lg ${colors}`}
      role={tone === "error" ? "alert" : "status"}
    >
      <p className="text-sm font-medium">{message}</p>
      {onDismiss && (
        <button
          aria-label="Dismiss notification"
          className="rounded-lg p-1 text-current hover:bg-black/5"
          onClick={onDismiss}
          type="button"
        >
          ×
        </button>
      )}
    </div>
  );
}
