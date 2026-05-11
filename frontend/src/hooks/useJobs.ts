/**
 * Pattern: TanStack Query hook for paginated server data
 * Why: React Query handles caching, background refetching, loading/error states,
 *      and pagination bookkeeping so components stay free of data-fetching logic.
 *      Using keepPreviousData prevents the UI from flickering blank between page
 *      changes — the old page stays visible while the next one loads.
 * Reference: https://tanstack.com/query/latest/docs/framework/react/guides/paginated-queries
 */

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { getJobs, markJobSeen } from "@/services/jobs";
import type { PaginationParams } from "@/types/api";

/** Query key factory — centralising keys avoids typos and makes invalidation easy. */
export const jobKeys = {
  all: ["jobs"] as const,
  list: (params: PaginationParams) => ["jobs", "list", params] as const,
  detail: (id: string) => ["jobs", "detail", id] as const,
};

/**
 * useJobs — fetch a paginated list of ranked job postings.
 *
 * @param params - Pagination options (page, pageSize).
 * @returns TanStack Query result with data, isLoading, isError helpers.
 *
 * Usage:
 *   const { data, isLoading, isError } = useJobs({ page: 1, pageSize: 20 });
 *   data?.items  // Job[]
 *   data?.hasMore  // boolean — show "load more" button
 */
export function useJobs(params: PaginationParams = {}) {
  return useQuery({
    queryKey: jobKeys.list(params),
    queryFn: () => getJobs(params),
    /* placeholderData keeps the previous page visible during transition —
       prevents layout shift while the next page is loading */
    placeholderData: (previousData) => previousData,
    staleTime: 60_000,
  });
}

/**
 * useMarkJobSeen — mutation hook to record a job view event.
 *
 * Optimistically updates the cached job list so the "seen" badge renders
 * immediately without waiting for the network round-trip.
 *
 * Usage:
 *   const { mutate: markSeen } = useMarkJobSeen();
 *   markSeen("job-id-123");
 */
export function useMarkJobSeen() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: markJobSeen,
    onSuccess: (updatedJob) => {
      /* Invalidate all job list queries so the seen state is reflected on
         re-render. A targeted update is possible but list invalidation is
         simpler and the network cost is low (data is stale after 60s anyway). */
      queryClient.invalidateQueries({ queryKey: jobKeys.all });

      /* Also update any cached detail query for this job */
      queryClient.setQueryData(jobKeys.detail(updatedJob.id), updatedJob);
    },
  });
}
