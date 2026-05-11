/**
 * Pattern: Centralised Axios instance with interceptors
 * Why: Creating one axios instance (instead of calling axios.get() directly
 *      everywhere) means we set the base URL and auth header in one place.
 *      If the token changes or the API URL moves, we update one file.
 *      Interceptors handle 401 responses globally so individual services do
 *      not need to repeat that logic.
 * Reference: https://axios-http.com/docs/instance
 */

import axios, { type InternalAxiosRequestConfig } from "axios";

/**
 * Base URL is read from the Vite environment variable VITE_API_BASE_URL.
 * During development this is usually http://localhost:8000/api.
 * In production it should be the deployed backend URL.
 * Fallback to /api so the Vite dev-proxy catches requests when the env var is
 * not set locally.
 */
const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "/api";

export const apiClient = axios.create({
  baseURL: BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 15_000,
});

/**
 * Request interceptor — attach the JWT from memory on every outgoing request.
 *
 * The token is stored in module-level state (not localStorage) to reduce XSS
 * exposure. Call setAuthToken() after a successful login to update it.
 */
let _authToken: string | null = null;

/** Call this after login to inject the token into subsequent requests. */
export function setAuthToken(token: string | null): void {
  _authToken = token;
}

apiClient.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    if (_authToken) {
      config.headers.Authorization = `Bearer ${_authToken}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

/**
 * Response interceptor — handle global error cases.
 *
 * 401: the token has expired or is invalid. Clear the stored token so the app
 *      can redirect to the login page. Individual components react to the
 *      auth state change via useAuth().
 */
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      setAuthToken(null);
      /* A custom event lets the auth context react without creating a circular
         import between this module and the auth context. */
      window.dispatchEvent(new Event("auth:expired"));
    }
    return Promise.reject(error);
  }
);

export default apiClient;
