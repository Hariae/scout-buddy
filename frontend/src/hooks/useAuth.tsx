/**
 * Pattern: Auth state hook backed by a React context
 * Why: Authentication state is global — header, feed, and preference form all
 *      need to know if the user is logged in. A context + hook pair lets any
 *      component read auth state without prop-drilling. We keep the token in
 *      memory (module scope) and only surface the User object through context
 *      to reduce the risk of accidentally persisting sensitive data.
 * Reference: https://react.dev/learn/passing-data-deeply-with-context
 */

import {
  createContext,
  useContext,
  useEffect,
  useState,
  useCallback,
  type ReactNode,
} from "react";
import { getMe, logout as logoutService } from "@/services/auth";
import { setAuthToken } from "@/services/api";
import type { User, AuthState } from "@/types/user";

/* ------------------------------------------------------------------ */
/* Context                                                              */
/* ------------------------------------------------------------------ */

interface AuthContextValue extends AuthState {
  login: (token: string, user: User) => void;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

/* ------------------------------------------------------------------ */
/* Provider                                                             */
/* ------------------------------------------------------------------ */

/**
 * AuthProvider — wrap the app (or a subtree) with this to enable useAuth().
 *
 * On mount it calls GET /me to restore an existing session if a token is
 * already present (e.g. from a previous OAuth callback in the same session).
 * Listens for the "auth:expired" event dispatched by the axios interceptor
 * to clear state on 401 responses.
 */
export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null | undefined>(undefined);
  const [token, setToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  /* Attempt to restore session on first load */
  useEffect(() => {
    let cancelled = false;

    async function restore() {
      const me = await getMe();
      if (!cancelled) {
        setUser(me ?? null);
        setIsLoading(false);
      }
    }

    restore();
    return () => {
      cancelled = true;
    };
  }, []);

  /* React to token expiry events fired by the axios interceptor */
  useEffect(() => {
    function handleExpired() {
      setUser(null);
      setToken(null);
    }

    window.addEventListener("auth:expired", handleExpired);
    return () => window.removeEventListener("auth:expired", handleExpired);
  }, []);

  const login = useCallback((newToken: string, newUser: User) => {
    setAuthToken(newToken);
    setToken(newToken);
    setUser(newUser);
  }, []);

  const logout = useCallback(async () => {
    await logoutService();
    setToken(null);
    setUser(null);
  }, []);

  const value: AuthContextValue = {
    user,
    token,
    isAuthenticated: user != null && user !== undefined,
    isLoading,
    login,
    logout,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

/* ------------------------------------------------------------------ */
/* Hook                                                                 */
/* ------------------------------------------------------------------ */

/**
 * useAuth — read authentication state and call login/logout from any component.
 *
 * Must be used inside an <AuthProvider> subtree. Throws a clear error if used
 * outside so misconfiguration is caught immediately in development.
 *
 * Usage:
 *   const { user, isAuthenticated, logout } = useAuth();
 */
export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside <AuthProvider>");
  }
  return ctx;
}
