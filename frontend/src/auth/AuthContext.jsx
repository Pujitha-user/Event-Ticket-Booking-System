import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

import {
  apiRequest,
  TOKEN_STORAGE_KEY,
  USER_STORAGE_KEY,
} from "../api/client.js";

const AuthContext = createContext(null);

function readStoredUser() {
  try {
    const value = localStorage.getItem(USER_STORAGE_KEY);
    return value ? JSON.parse(value) : null;
  } catch {
    localStorage.removeItem(USER_STORAGE_KEY);
    return null;
  }
}

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_STORAGE_KEY));
  const [user, setUser] = useState(readStoredUser);
  const [isLoading, setIsLoading] = useState(Boolean(localStorage.getItem(TOKEN_STORAGE_KEY)));
  const [authError, setAuthError] = useState("");

  const restoreSession = useCallback(async () => {
    const storedToken = localStorage.getItem(TOKEN_STORAGE_KEY);
    if (!storedToken) {
      setToken(null);
      setUser(null);
      setIsLoading(false);
      return;
    }
    setToken(storedToken);
    setIsLoading(true);
    setAuthError("");
    try {
      const currentUser = await apiRequest("/api/auth/me");
      setUser(currentUser);
      localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(currentUser));
    } catch (error) {
      if (error.status !== 401) setAuthError(error.message);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    const onExpired = () => {
      setToken(null);
      setUser(null);
      setAuthError("");
      setIsLoading(false);
    };
    window.addEventListener("auth:expired", onExpired);
    if (localStorage.getItem(TOKEN_STORAGE_KEY)) void restoreSession();
    else setIsLoading(false);
    return () => window.removeEventListener("auth:expired", onExpired);
  }, [restoreSession]);

  const login = useCallback(async ({ email, password }) => {
    const result = await apiRequest("/api/auth/login", {
      method: "POST",
      body: { email, password },
    });
    localStorage.setItem(TOKEN_STORAGE_KEY, result.access_token);
    setToken(result.access_token);
    setIsLoading(true);
    setAuthError("");
    try {
      const currentUser = await apiRequest("/api/auth/me");
      setUser(currentUser);
      localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(currentUser));
      return currentUser;
    } finally {
      setIsLoading(false);
    }
  }, []);

  const register = useCallback(async ({ name, email, password }) => {
    await apiRequest("/api/auth/register", {
      method: "POST",
      body: { name, email, password },
    });
    return login({ email, password });
  }, [login]);

  const logout = useCallback(() => {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    localStorage.removeItem(USER_STORAGE_KEY);
    setToken(null);
    setUser(null);
    setAuthError("");
  }, []);

  const value = useMemo(
    () => ({
      user,
      token,
      isLoading,
      authError,
      isAdmin: user?.role === "admin",
      login,
      register,
      logout,
      restoreSession,
    }),
    [user, token, isLoading, authError, login, register, logout, restoreSession],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used within AuthProvider");
  return context;
}
