/**
 * Type definitions for user identity and authentication state.
 *
 * Auth in this app flows through LinkedIn OAuth. The backend exchanges the
 * LinkedIn code for a JWT that the frontend stores in memory (not localStorage)
 * to reduce XSS exposure. These types model that flow.
 */

/** Profile data for the authenticated user, as returned by GET /me. */
export interface User {
  id: string;
  /** Display name from LinkedIn profile */
  name: string;
  email: string;
  /** LinkedIn profile picture URL — may be undefined if not granted */
  avatarUrl?: string;
  /** ISO 8601 timestamp of when the account was created */
  createdAt: string;
}

/**
 * AuthState represents the current authentication lifecycle.
 * This is intentionally not stored in the React Query cache — it lives in a
 * dedicated auth context so any component can read it synchronously without
 * triggering a network request.
 */
export interface AuthState {
  /** null means not yet loaded; User means authenticated; undefined means unauthenticated */
  user: User | null | undefined;
  /** JWT from the backend — kept in memory only */
  token: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
}
