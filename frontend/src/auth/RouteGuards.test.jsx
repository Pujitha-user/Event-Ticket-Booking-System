import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { MemoryRouter, Route, Routes } from "react-router-dom";

import { AdminRoute, ProtectedRoute } from "./RouteGuards.jsx";

vi.mock("./AuthContext.jsx", () => ({ useAuth: vi.fn() }));
import { useAuth } from "./AuthContext.jsx";

describe("route guards", () => {
  it("redirects unauthenticated visitors to login", () => {
    useAuth.mockReturnValue({ user: null, isLoading: false });

    render(
      <MemoryRouter initialEntries={["/bookings"]}>
        <Routes>
          <Route path="/login" element={<p>Login page</p>} />
          <Route
            path="/bookings"
            element={
              <ProtectedRoute>
                <p>Private bookings</p>
              </ProtectedRoute>
            }
          />
        </Routes>
      </MemoryRouter>,
    );

    expect(screen.getByText("Login page")).toBeInTheDocument();
    expect(screen.queryByText("Private bookings")).not.toBeInTheDocument();
  });

  it("redirects non-admin users away from admin routes", () => {
    useAuth.mockReturnValue({
      user: { id: 1, role: "user" },
      isLoading: false,
      isAdmin: false,
    });

    render(
      <MemoryRouter initialEntries={["/admin"]}>
        <Routes>
          <Route path="/" element={<p>Events home</p>} />
          <Route
            path="/admin"
            element={
              <AdminRoute>
                <p>Admin tools</p>
              </AdminRoute>
            }
          />
        </Routes>
      </MemoryRouter>,
    );

    expect(screen.getByText("Events home")).toBeInTheDocument();
    expect(screen.queryByText("Admin tools")).not.toBeInTheDocument();
  });
});
