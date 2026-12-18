import { useQueryClient } from "@tanstack/react-query";
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { refreshAccessToken, setAccessToken, setOnAuthLost } from "../api/client";
import { authApi, type User } from "../api/endpoints";

type AuthState =
  | { status: "loading" }
  | { status: "anon" }
  | { status: "authed"; user: User };

interface AuthContextValue {
  state: AuthState;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AuthState>({ status: "loading" });
  const qc = useQueryClient();

  const clear = useCallback(() => {
    setAccessToken(null);
    qc.clear(); // never show one user's cached data to the next
    setState({ status: "anon" });
  }, [qc]);

  // Restore the session after a reload using the httpOnly refresh cookie.
  useEffect(() => {
    setOnAuthLost(clear);
    refreshAccessToken()
      .then(() => authApi.me())
      .then((user) => setState({ status: "authed", user }))
      .catch(() => setState({ status: "anon" }));
    return () => setOnAuthLost(null);
  }, [clear]);

  const login = useCallback(async (email: string, password: string) => {
    const { access_token } = await authApi.login(email, password);
    setAccessToken(access_token);
    const user = await authApi.me();
    setState({ status: "authed", user });
  }, []);

  const register = useCallback(
    async (email: string, password: string) => {
      await authApi.register(email, password);
      await login(email, password);
    },
    [login],
  );

  const logout = useCallback(async () => {
    try {
      await authApi.logout();
    } finally {
      clear();
    }
  }, [clear]);

  const value = useMemo(() => ({ state, login, register, logout }), [state, login, register, logout]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside <AuthProvider>");
  return ctx;
}
