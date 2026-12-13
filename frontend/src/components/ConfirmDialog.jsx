import { Button } from "./Button.jsx";

export function ConfirmDialog({
  open,
  title,
  message,
  confirmLabel = "Confirm",
  error = "",
  loading = false,
  onCancel,
  onConfirm,
}) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-slate-950/50 p-4 backdrop-blur-sm">
      <section
        aria-labelledby="confirm-title"
        aria-modal="true"
        className="w-full max-w-md rounded-3xl bg-white p-6 shadow-2xl"
        role="dialog"
      >
        <h2 className="text-xl font-bold text-slate-900" id="confirm-title">{title}</h2>
        <p className="mt-2 text-sm leading-6 text-slate-600">{message}</p>
        {error && <p className="mt-4 rounded-xl bg-rose-50 p-3 text-sm text-rose-700" role="alert">{error}</p>}
        <div className="mt-6 flex justify-end gap-3">
          <Button onClick={onCancel} variant="secondary">Keep it</Button>
          <Button loading={loading} onClick={onConfirm} variant="danger">{confirmLabel}</Button>
        </div>
      </section>
    </div>
  );
}
