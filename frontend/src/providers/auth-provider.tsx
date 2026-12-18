"use client";

import { useQueryClient } from "@tanstack/react-query";
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

import { api, refreshSession, setAccessToken } from "@/lib/api";
import type { AuthPayload, User } from "@/types/api";

type AuthContextValue = {
  user: User | null;
  ready: boolean;
  login: (email: string, password: string) => Promise<User>;
  register: (email: string, password: string, fullName: string) => Promise<User>;
  logout: () => Promise<void>;
  setUser: (user: User) => void;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const queryClient = useQueryClient();
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    // Restore the session from the refresh cookie on first load.
    refreshSession().then((payload) => {
      setUser(payload?.user ?? null);
      setReady(true);
    });
  }, []);

  const login = useCallback(
    async (email: string, password: string) => {
      const { data } = await api<AuthPayload>("/auth/login", { method: "POST", body: { email, password } });
      setAccessToken(data.accessToken);
      setUser(data.user);
      queryClient.invalidateQueries();
      return data.user;
    },
    [queryClient],
  );

  const register = useCallback(
    async (email: string, password: string, fullName: string) => {
      await api<User>("/auth/register", { method: "POST", body: { email, password, fullName } });
      return login(email, password);
    },
    [login],
  );

  const logout = useCallback(async () => {
    try {
      await api<void>("/auth/logout", { method: "POST", csrf: true });
    } finally {
      setAccessToken(null);
      setUser(null);
      queryClient.clear();
    }
  }, [queryClient]);

  const value = useMemo(() => ({ user, ready, login, register, logout, setUser }), [user, ready, login, register, logout]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}

export const isStaffRole = (user: User | null) => user?.role === "staff" || user?.role === "admin";
