/**
 * Type definitions for job-related domain objects.
 *
 * These interfaces are intentionally kept flat and serialisation-friendly so
 * they can be passed directly through React Query cache, localStorage, and the
 * REST API without transformation. Nested objects are used only where the
 * nesting is semantically meaningful (e.g. salary is a unit-value pair).
 */

/** Salary range with currency and period — optional because many postings omit it. */
export interface SalaryRange {
  min: number;
  max: number;
  currency: string;
  /** e.g. "yearly", "monthly", "hourly" */
  period: string;
}

/** A single job posting as returned by the backend /jobs endpoint. */
export interface Job {
  id: string;
  title: string;
  company: string;
  location: string;
  /** "remote" | "hybrid" | "onsite" */
  workMode: "remote" | "hybrid" | "onsite";
  /** Plain-text or lightly-formatted job description */
  description: string;
  /** URL to the original posting (e.g. LinkedIn job URL) */
  postingUrl: string;
  salary?: SalaryRange;
  /** Skills or keywords extracted from the posting */
  tags: string[];
  postedAt: string; // ISO 8601
  /** Whether the current user has already viewed this posting */
  seen: boolean;
}

/**
 * A user's saved job search preferences, persisted on the backend and used by
 * the AI engine to rank incoming postings.
 */
export interface JobPreference {
  id: string;
  userId: string;
  /** Job titles the user is interested in */
  targetTitles: string[];
  /** Technologies / skills the user wants to use */
  desiredSkills: string[];
  /** Locations or "remote" */
  preferredLocations: string[];
  preferredWorkMode: "remote" | "hybrid" | "onsite" | "any";
  /** Minimum salary the user will consider, in their local currency */
  minimumSalary?: number;
  updatedAt: string; // ISO 8601
}

/**
 * A job posting enriched with an AI-generated relevance score and reasoning.
 * The ai-engine writes these back to the backend after ranking a batch of jobs.
 */
export interface JobMatch {
  job: Job;
  /** 0–1 relevance score produced by the AI engine */
  score: number;
  /** Short human-readable explanation of why the AI ranked this job here */
  reasoning: string;
  matchedSkills: string[];
}
