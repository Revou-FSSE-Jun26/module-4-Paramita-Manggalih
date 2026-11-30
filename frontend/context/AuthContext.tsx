"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import type { SafeUser } from "@/lib/sessionServer";

export type AuthContextValue = {
  accessToken: string | null;
  user: SafeUser | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  establishSession: (accessToken: string) => Promise<SafeUser>;
  refreshSession: () => Promise<void>;
  updateUser: (user: SafeUser) => void;
  logout: () => Promise<void>;
};

type SessionEnvelope = {
  data?: {
    access_token?: unknown;
    user?: unknown;
  };
  error?: unknown;
};

function isSafeUser(value: unknown): value is SafeUser {
  if (typeof value !== "object" || value === null) return false;
  const candidate = value as Record<string, unknown>;
  const validId = (typeof candidate.id === "string" && candidate.id.trim().length > 0)
    || (typeof candidate.id === "number" && Number.isFinite(candidate.id));
  return validId
    && typeof candidate.name === "string"
    && candidate.name.trim().length > 0
    && typeof candidate.email === "string"
    && candidate.email.trim().length > 0;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [user, setUser] = useState<SafeUser | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const refreshSession = useCallback(async () => {
    setIsLoading(true);
    try {
      const response = await fetch("/api/session", {
        method: "GET",
        cache: "no-store",
        headers: { Accept: "application/json" },
      });
      const payload = await response.json().catch(() => null) as SessionEnvelope | null;
      const token = payload?.data?.access_token;
      const restoredUser = payload?.data?.user;

      if (!response.ok || typeof token !== "string" || !isSafeUser(restoredUser)) {
        throw new Error("No valid session is available");
      }

      setAccessToken(token);
      setUser(restoredUser);
    } catch {
      setAccessToken(null);
      setUser(null);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshSession();
  }, [refreshSession]);

  const updateUser = useCallback((nextUser: SafeUser) => {
    setUser(nextUser);
  }, []);

  const establishSession = useCallback(async (token: string): Promise<SafeUser> => {
    if (!token.trim()) throw new Error("Access token is required");

    // Keep the primary token in memory only. The Route Handler independently
    // validates it against Flask before writing the HttpOnly SSR mirror cookie.
    setAccessToken(token);
    setUser(null);

    try {
      const response = await fetch("/api/session", {
        method: "POST",
        headers: {
          Accept: "application/json",
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ access_token: token }),
      });
      const payload = await response.json().catch(() => null) as SessionEnvelope | null;
      const validatedUser = payload?.data?.user;

      if (!response.ok || !isSafeUser(validatedUser)) {
        const message = typeof payload?.error === "string" ? payload.error : "Unable to establish session";
        throw new Error(message);
      }

      setUser(validatedUser);
      return validatedUser;
    } catch (error) {
      setAccessToken(null);
      setUser(null);
      throw error;
    }
  }, []);

  const logout = useCallback(async () => {
    try {
      const response = await fetch("/api/session/logout", {
        method: "POST",
        headers: { Accept: "application/json" },
        cache: "no-store",
      });

      if (!response.ok) {
        throw new Error("Unable to clear the server session");
      }
    } finally {
      // Always clear client memory, even when the server request fails.
      setAccessToken(null);
      setUser(null);
    }
  }, []);

  const value = useMemo<AuthContextValue>(() => ({
    accessToken,
    user,
    isAuthenticated: Boolean(accessToken && user),
    isLoading,
    establishSession,
    refreshSession,
    updateUser,
    logout,
  }), [accessToken, user, isLoading, establishSession, refreshSession, updateUser, logout]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return context;
}