"use client";

import { createContext, useCallback, useEffect, useState } from "react";
import type { ReactNode } from "react";
import { createApiClient } from "@/lib/api";
import type { User } from "@/lib/types";

interface AuthContextValue {
  user: User | null;
  token: string | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  signup: (email: string, password: string) => Promise<void>;
  logout: () => void;
}

export const AuthContext = createContext<AuthContextValue | null>(null);

const TOKEN_KEY = "nihongo_token";
const REFRESH_KEY = "nihongo_refresh";

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const stored = localStorage.getItem(TOKEN_KEY);
    if (!stored) {
      setIsLoading(false);
      return;
    }
    const api = createApiClient(stored);
    api.auth
      .me()
      .then((res) => {
        setUser(res.user);
        setToken(stored);
      })
      .catch(() => {
        localStorage.removeItem(TOKEN_KEY);
        localStorage.removeItem(REFRESH_KEY);
      })
      .finally(() => setIsLoading(false));
  }, []);

  const saveSession = useCallback((accessToken: string, refreshToken: string) => {
    localStorage.setItem(TOKEN_KEY, accessToken);
    localStorage.setItem(REFRESH_KEY, refreshToken);
    document.cookie = `nihongo_token=1; path=/; max-age=${60 * 60 * 24 * 7}; SameSite=Lax`;
  }, []);

  const clearSession = useCallback(() => {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(REFRESH_KEY);
    document.cookie = "nihongo_token=; path=/; max-age=0";
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const api = createApiClient(null);
    const res = await api.auth.signIn(email, password);
    saveSession(res.session.access_token, res.session.refresh_token);
    setToken(res.session.access_token);
    setUser(res.user);
  }, [saveSession]);

  const signup = useCallback(async (email: string, password: string) => {
    const api = createApiClient(null);
    const res = await api.auth.signUp(email, password);
    if (res.session) {
      saveSession(res.session.access_token, res.session.refresh_token);
      setToken(res.session.access_token);
      setUser(res.user);
    }
  }, [saveSession]);

  const logout = useCallback(() => {
    if (token) {
      const api = createApiClient(token);
      api.auth.signOut().catch(() => {});
    }
    clearSession();
    setToken(null);
    setUser(null);
  }, [token, clearSession]);

  return (
    <AuthContext.Provider value={{ user, token, isLoading, login, signup, logout }}>
      {children}
    </AuthContext.Provider>
  );
}
