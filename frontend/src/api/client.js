export const TOKEN_STORAGE_KEY = "access_token";
export const USER_STORAGE_KEY = "user";
const API_BASE_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/+$/, "");

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function messageFromDetail(detail, status) {
  if (Array.isArray(detail)) {
    return detail
      .map((item) => item?.msg || item?.message || String(item))
      .join("; ");
  }
  if (typeof detail === "string" && detail.trim()) return detail;
  return `Request failed with status ${status}`;
}

function expireSession() {
  localStorage.removeItem(TOKEN_STORAGE_KEY);
  localStorage.removeItem(USER_STORAGE_KEY);
  window.dispatchEvent(new CustomEvent("auth:expired"));
  if (window.location.pathname !== "/login") {
    window.history.replaceState({}, "", "/login");
    window.dispatchEvent(new PopStateEvent("popstate"));
  }
}

export async function apiRequest(path, options = {}) {
  const token = localStorage.getItem(TOKEN_STORAGE_KEY);
  const headers = { ...options.headers };
  const request = { ...options, headers };

  if (token) headers.Authorization = `Bearer ${token}`;
  if (options.body !== undefined && typeof options.body !== "string") {
    headers["Content-Type"] = "application/json";
    request.body = JSON.stringify(options.body);
  }

  const url = `${API_BASE_URL}${path}`;
  const response = await fetch(url, request);
  if (response.status === 204) return null;

  const payload = await response.json();
  if (!response.ok) {
    const requestPath = new URL(url).pathname;
    if (response.status === 401 && requestPath !== "/api/auth/login") {
      expireSession();
    }
    throw new ApiError(
      response.status,
      messageFromDetail(payload?.detail, response.status),
    );
  }
  return payload;
}
