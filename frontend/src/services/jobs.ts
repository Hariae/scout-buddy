/**
 * Job service — thin wrappers around the backend /jobs endpoints.
 *
 * Pattern: Service layer separating HTTP concerns from UI logic
 * Why: Components and hooks should not contain raw axios calls. Keeping HTTP
 *      calls here means if the API contract changes (URL, method, payload
 *      shape) we update one file rather than hunting through components.
 */

import apiClient from "@/services/api";
import type { Job } from "@/types/job";
import type { PaginatedResponse, PaginationParams } from "@/types/api";

/**
 * Fetch a paginated list of jobs for the current user.
 *
 * @param params - Optional page and pageSize query parameters.
 * @returns A paginated list of Job objects ranked by the AI engine.
 *
 * @example
 * const result = await getJobs({ page: 1, pageSize: 20 });
 * console.log(result.items); // Job[]
 */
export async function getJobs(
  params: PaginationParams = {}
): Promise<PaginatedResponse<Job>> {
  const { data } = await apiClient.get<PaginatedResponse<Job>>("/jobs", {
    params: {
      page: params.page ?? 1,
      page_size: params.pageSize ?? 20,
    },
  });
  return data;
}

/**
 * Fetch a single job posting by its ID.
 *
 * @param id - The unique job identifier.
 * @returns The full Job object including description and metadata.
 *
 * @example
 * const job = await getJobById("abc123");
 */
export async function getJobById(id: string): Promise<Job> {
  const { data } = await apiClient.get<Job>(`/jobs/${id}`);
  return data;
}

/**
 * Mark a job posting as seen by the current user.
 *
 * This signals to the backend and AI engine that the user has viewed the job.
 * The engine uses "seen" signals to avoid re-surfacing already-reviewed postings
 * and to improve future ranking for this user.
 *
 * @param id - The unique job identifier to mark as seen.
 * @returns The updated Job object with seen: true.
 *
 * @example
 * await markJobSeen("abc123");
 */
export async function markJobSeen(id: string): Promise<Job> {
  const { data } = await apiClient.patch<Job>(`/jobs/${id}/seen`);
  return data;
}
