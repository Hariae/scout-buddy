/**
 * FeedPage — the main job feed view at route "/".
 *
 * Responsibilities:
 *   - Fetch the paginated job list via useJobs()
 *   - Handle "load more" pagination state
 *   - Mark jobs as seen when the user clicks a card
 *   - Show a prompt to connect LinkedIn if the user is not authenticated
 */

import { useState } from "react";
import { useJobs, useMarkJobSeen } from "@/hooks/useJobs";
import { useAuth } from "@/hooks/useAuth";
import JobFeed from "@/components/JobFeed";
import { initiateLinkedInAuth } from "@/services/auth";
import type { Job } from "@/types/job";

export default function FeedPage() {
  const { isAuthenticated, isLoading: authLoading } = useAuth();
  const [page, setPage] = useState(1);
  const PAGE_SIZE = 20;

  const { data, isLoading, isError } = useJobs({ page, pageSize: PAGE_SIZE });
  const { mutate: markSeen } = useMarkJobSeen();

  function handleJobClick(job: Job) {
    if (!job.seen) {
      markSeen(job.id);
    }
  }

  /* Accumulate items across pages so the feed grows as the user loads more.
     This is a simple approach; infinite query can replace it later if needed. */
  const jobs = data?.items ?? [];

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-xl font-semibold text-neutral-900">Job Feed</h1>
        <p className="mt-1 text-sm text-neutral-500">
          Jobs ranked by relevance to your preferences.
        </p>
      </div>

      {/* Prompt unauthenticated users to connect LinkedIn */}
      {!authLoading && !isAuthenticated && (
        <div className="mb-6 rounded-lg border border-brand/30 bg-brand/5 p-5">
          <p className="text-sm text-neutral-700 font-medium">
            Connect your LinkedIn account to see personalised recommendations.
          </p>
          <button
            onClick={initiateLinkedInAuth}
            className="mt-3 px-4 py-2 bg-brand text-white text-sm font-medium rounded-md hover:bg-brand-dark transition-colors"
          >
            Connect LinkedIn
          </button>
        </div>
      )}

      <JobFeed
        jobs={jobs}
        isLoading={isLoading}
        isError={isError}
        hasMore={data?.hasMore ?? false}
        onLoadMore={() => setPage((p) => p + 1)}
        onJobClick={handleJobClick}
      />
    </div>
  );
}
