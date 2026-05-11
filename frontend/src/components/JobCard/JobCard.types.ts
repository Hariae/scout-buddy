/**
 * Type definitions for the JobCard component.
 *
 * Keeping prop types in a separate file makes it easy to import them in tests
 * and in parent components that need to build a JobCardProps object before
 * rendering. It also keeps index.tsx focused on rendering logic.
 */

import type { Job } from "@/types/job";

export interface JobCardProps {
  /** The job posting to display */
  job: Job;
  /**
   * Called when the user clicks the card body (not a link/button inside it).
   * Use this to open a detail drawer or mark the job as seen.
   */
  onClick?: (job: Job) => void;
  /**
   * If true, the card renders in a "compact" mode (single line of description)
   * suitable for dense feed views. Defaults to false (full card with 3-line
   * description preview).
   */
  compact?: boolean;
  /** Additional className applied to the root element for layout overrides */
  className?: string;
}
