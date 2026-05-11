/**
 * REUSABILITY
 * -----------
 * What it does:
 *   Renders a vertically-scrollable list of JobCard components. Handles the
 *   empty state, loading skeleton, and error message so callers don't repeat
 *   that logic. Supports pagination via a "Load more" button.
 *
 * Props:
 *   jobs        — array of Job objects to display
 *   isLoading   — show skeleton cards while the first page is fetching
 *   isError     — show an error message instead of the list
 *   hasMore     — whether to show the "Load more" button
 *   onLoadMore  — called when the user clicks "Load more"
 *   onJobClick  — forwarded to each JobCard's onClick handler
 *
 * How to reuse in other projects:
 *   Replace the Job type with your own data type and update the JobCard import.
 *   The loading skeleton and empty-state patterns are generic and can be
 *   extracted to a generic <List> component if needed.
 */

import JobCard from "@/components/JobCard";
import type { Job } from "@/types/job";

interface JobFeedProps {
  jobs: Job[];
  isLoading?: boolean;
  isError?: boolean;
  hasMore?: boolean;
  onLoadMore?: () => void;
  onJobClick?: (job: Job) => void;
}

/* ------------------------------------------------------------------ */
/* Loading skeleton                                                     */
/* ------------------------------------------------------------------ */

function SkeletonCard() {
  return (
    <div className="bg-white border border-neutral-200 rounded-lg p-4 animate-pulse">
      <div className="h-4 bg-neutral-200 rounded w-3/4" />
      <div className="mt-2 h-3 bg-neutral-200 rounded w-1/2" />
      <div className="mt-3 space-y-2">
        <div className="h-3 bg-neutral-200 rounded" />
        <div className="h-3 bg-neutral-200 rounded w-5/6" />
        <div className="h-3 bg-neutral-200 rounded w-4/6" />
      </div>
      <div className="mt-3 flex gap-2">
        <div className="h-5 w-16 bg-neutral-200 rounded" />
        <div className="h-5 w-20 bg-neutral-200 rounded" />
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* JobFeed                                                              */
/* ------------------------------------------------------------------ */

export default function JobFeed({
  jobs,
  isLoading = false,
  isError = false,
  hasMore = false,
  onLoadMore,
  onJobClick,
}: JobFeedProps) {
  if (isLoading && jobs.length === 0) {
    return (
      <div className="space-y-3" aria-label="Loading jobs" aria-busy="true">
        {Array.from({ length: 5 }).map((_, i) => (
          <SkeletonCard key={i} />
        ))}
      </div>
    );
  }

  if (isError) {
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 p-6 text-center">
        <p className="text-sm text-red-700 font-medium">
          Failed to load jobs. Please try again.
        </p>
        <p className="mt-1 text-xs text-red-500">
          If the problem persists, check that the backend service is running.
        </p>
      </div>
    );
  }

  if (!isLoading && jobs.length === 0) {
    return (
      <div className="rounded-lg border border-neutral-200 bg-white p-10 text-center">
        <p className="text-neutral-500 text-sm">No jobs found.</p>
        <p className="mt-1 text-xs text-neutral-400">
          Update your preferences to see more recommendations.
        </p>
      </div>
    );
  }

  return (
    <section aria-label="Job feed">
      <ol className="space-y-3 list-none">
        {jobs.map((job) => (
          <li key={job.id}>
            <JobCard job={job} onClick={onJobClick} />
          </li>
        ))}
      </ol>

      {/* Load more */}
      {hasMore && (
        <div className="mt-6 text-center">
          <button
            onClick={onLoadMore}
            disabled={isLoading}
            className="px-5 py-2 text-sm font-medium text-brand border border-brand rounded-md hover:bg-brand hover:text-white transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isLoading ? "Loading…" : "Load more jobs"}
          </button>
        </div>
      )}
    </section>
  );
}
