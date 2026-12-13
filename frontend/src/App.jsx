import { Navigate, Outlet, Route, Routes } from "react-router-dom";

import { AuthProvider, useAuth } from "./auth/AuthContext.jsx";
import { AdminRoute, ProtectedRoute } from "./auth/RouteGuards.jsx";
import { Navbar } from "./components/Navbar.jsx";
import { AdminPage } from "./pages/Admin.jsx";
import { BookingsPage } from "./pages/Bookings.jsx";
import { EventsPage } from "./pages/Events.jsx";
import { LoginPage } from "./pages/Login.jsx";
import { RegisterPage } from "./pages/Register.jsx";

function SiteLayout() {
  return (
    <div className="min-h-screen bg-slate-50">
      <Navbar />
      <Outlet />
    </div>
  );
}

function PublicOnly({ children }) {
  const { user, isLoading } = useAuth();
  if (isLoading) {
    return <div className="grid min-h-screen place-items-center" role="status">Restoring your session…</div>;
  }
  if (user) return <Navigate to="/" replace />;
  return children;
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<PublicOnly><LoginPage /></PublicOnly>} />
      <Route path="/register" element={<PublicOnly><RegisterPage /></PublicOnly>} />
      <Route element={<ProtectedRoute><SiteLayout /></ProtectedRoute>}>
        <Route index element={<EventsPage />} />
        <Route path="/bookings" element={<BookingsPage />} />
        <Route path="/admin" element={<AdminRoute><AdminPage /></AdminRoute>} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AppRoutes />
    </AuthProvider>
  );
}
