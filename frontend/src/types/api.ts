/**
 * Generic API response envelope types.
 *
 * Pattern: Envelope pattern for REST API responses
 * Why: Wrapping every response in a consistent envelope means the frontend
 *      always knows where to find data vs. error messages, regardless of the
 *      specific endpoint. This also makes it easy to add global response
 *      interceptors (e.g. for 401 handling) in the axios instance.
 * Reference: https://jsonapi.org/ (we follow a simplified version)
 */

/**
 * Standard response wrapper for all backend API calls.
 * On success: data is populated, error is null.
 * On failure: data is null, error describes the problem.
 *
 * @template T - The shape of the successful response payload
 */
export interface ApiResponse<T> {
  data: T | null;
  error: string | null;
  /** HTTP status code, mirrored from the response for convenience */
  status: number;
}

/**
 * Paginated list response, extended from ApiResponse.
 * The backend returns this shape for any endpoint that returns a list.
 *
 * @template T - The item type in the list
 */
export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  /** Current page number (1-indexed) */
  page: number;
  /** Number of items per page */
  pageSize: number;
  /** True if there are more pages to fetch */
  hasMore: boolean;
}

/**
 * Parameters accepted by paginated list endpoints.
 * Pass these as query params via axios: api.get("/jobs", { params: paginationParams })
 */
export interface PaginationParams {
  page?: number;
  pageSize?: number;
}
