import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { apiRequest } from "./client.js";

describe("apiRequest", () => {
  beforeEach(() => {
    localStorage.clear();
    window.history.replaceState({}, "", "/");
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  it("adds the bearer token and JSON headers to requests", async () => {
    localStorage.setItem("access_token", "stored-token");
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ ok: true }), { status: 200 }),
    );
    vi.stubGlobal("fetch", fetchMock);

    await apiRequest("/api/events/search", {
      method: "POST",
      body: { name: "summit" },
    });

    expect(fetchMock).toHaveBeenCalledWith(
      "http://localhost:8000/api/events/search",
      expect.objectContaining({
        method: "POST",
        headers: expect.objectContaining({
          Authorization: "Bearer stored-token",
          "Content-Type": "application/json",
        }),
        body: JSON.stringify({ name: "summit" }),
      }),
    );
    fetchMock.mockResolvedValue(new Response(null, { status: 204 }));
    await expect(apiRequest("/api/events/1", { method: "DELETE" })).resolves.toBeNull();
  });

  it("joins validation messages from a 422 response", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            detail: [{ msg: "Name is required" }, { msg: "Invalid email" }],
          }),
          { status: 422 },
        ),
      ),
    );

    await expect(apiRequest("/api/auth/register")).rejects.toMatchObject({
      name: "ApiError",
      status: 422,
      message: "Name is required; Invalid email",
    });
  });

  it("clears the session and redirects after a non-login 401", async () => {
    localStorage.setItem("access_token", "expired-token");
    localStorage.setItem("user", JSON.stringify({ id: 1 }));
    window.history.replaceState({}, "", "/events");
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: "Not authenticated" }), { status: 401 }),
      ),
    );

    await expect(apiRequest("/api/auth/me")).rejects.toMatchObject({
      status: 401,
      message: "Not authenticated",
    });

    expect(localStorage.getItem("access_token")).toBeNull();
    expect(localStorage.getItem("user")).toBeNull();
    expect(window.location.pathname).toBe("/login");
  });

  it("does not clear or redirect the session for a login 401", async () => {
    localStorage.setItem("access_token", "existing-token");
    window.history.replaceState({}, "", "/login");
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: "Invalid credentials" }), { status: 401 }),
      ),
    );

    await expect(
      apiRequest("/api/auth/login", { method: "POST", body: { email: "x", password: "x" } }),
    ).rejects.toMatchObject({ status: 401 });

    expect(localStorage.getItem("access_token")).toBe("existing-token");
    expect(window.location.pathname).toBe("/login");
  });
});
