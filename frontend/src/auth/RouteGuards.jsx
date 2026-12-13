import { Navigate, useLocation } from "react-router-dom";

import { useAuth } from "./AuthContext.jsx";

function LoadingSession() {
  return (
    <div className="grid min-h-screen place-items-center" role="status">
      <span className="rounded-full bg-white px-5 py-3 text-sm font-semibold text-indigo-700 shadow">
        Restoring your session…
      </span>
    </div>
  );
}

export function ProtectedRoute({ children }) {
  const { user, isLoading, authError, restoreSession } = useAuth();
  const location = useLocation();

  if (isLoading) return <LoadingSession />;
  if (authError) {
    return (
      <div className="grid min-h-screen place-items-center p-6">
        <div className="max-w-md rounded-3xl bg-white p-8 text-center shadow-xl">
          <p className="text-sm font-semibold text-rose-700" role="alert">{authError}</p>
          <button className="btn-primary mt-5" onClick={restoreSession}>Retry</button>
        </div>
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace state={{ from: location }} />;
  return children;
}

export function AdminRoute({ children }) {
  const { user, isAdmin, isLoading } = useAuth();
  if (isLoading) return <LoadingSession />;
  if (!user) return <Navigate to="/login" replace />;
  if (!isAdmin) return <Navigate to="/" replace />;
  return children;
}
