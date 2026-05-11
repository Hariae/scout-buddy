/**
 * Auth service — LinkedIn OAuth integration stubs.
 *
 * Pattern: Service layer for auth flows
 * Why: OAuth flows involve redirect URLs, state parameters, and token exchange
 *      — all details that should live in a service, not a component.
 *      These are stubs now; fill in the backend endpoint paths as they are
 *      implemented in the FastAPI backend.
 */

import apiClient, { setAuthToken } from "@/services/api";
import type { User } from "@/types/user";

/**
 * Fetch the currently authenticated user's profile.
 * Returns null if the request fails with 401 (not logged in).
 *
 * @example
 * const user = await getMe();
 * if (user) console.log(user.name);
 */
export async function getMe(): Promise<User | null> {
  try {
    const { data } = await apiClient.get<User>("/auth/me");
    return data;
  } catch {
    /* 401 is handled globally in the axios interceptor; any other error
       also means we treat the user as unauthenticated for now. */
    return null;
  }
}

/**
 * Kick off the LinkedIn OAuth flow.
 *
 * This redirects the browser to the backend's /auth/linkedin/start endpoint,
 * which builds the LinkedIn authorisation URL (with state + PKCE if used) and
 * returns a redirect response. The user lands on LinkedIn's consent screen and
 * is then sent to /auth/callback in this SPA.
 *
 * @stub — update the endpoint path once the backend route is confirmed.
 */
export function initiateLinkedInAuth(): void {
  /* Full-page redirect — we leave the SPA and come back via /auth/callback */
  window.location.href = `${import.meta.env.VITE_API_BASE_URL ?? "/api"}/auth/linkedin/start`;
}

/**
 * Exchange the LinkedIn OAuth callback code for a backend JWT.
 *
 * Called by AuthCallbackPage after LinkedIn redirects to /auth/callback?code=...
 * The backend validates the code with LinkedIn and returns a signed JWT.
 *
 * @param code - The authorisation code from LinkedIn's redirect query param.
 * @returns The JWT token string, or null on failure.
 *
 * @stub — update payload shape to match the backend's expected body.
 */
export async function exchangeLinkedInCode(
  code: string
): Promise<{ token: string; user: User } | null> {
  try {
    const { data } = await apiClient.post<{ token: string; user: User }>(
      "/auth/linkedin/callback",
      { code }
    );
    /* Store the token so subsequent requests are authenticated */
    setAuthToken(data.token);
    return data;
  } catch {
    return null;
  }
}

/**
 * Log the user out by clearing the in-memory token.
 * Optionally calls the backend to invalidate the session server-side.
 *
 * @stub — add a backend call to /auth/logout if session invalidation is needed.
 */
export async function logout(): Promise<void> {
  setAuthToken(null);
  /* TODO: call apiClient.post("/auth/logout") once the backend implements it */
}
