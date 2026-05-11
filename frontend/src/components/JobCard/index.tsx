/**
 * REUSABILITY
 * -----------
 * What it does:
 *   Renders a single job posting as a card. Shows title, company, location,
 *   work mode badge, salary (if present), tag chips, and a truncated
 *   description. Each text field has a copy-to-clipboard button so users
 *   can quickly grab titles and company names for their own tracking.
 *
 * Props:
 *   job       — the Job object to render (required)
 *   onClick   — optional handler called when the card body is clicked
 *   compact   — if true, show a 1-line description instead of 3-line preview
 *   className — extra Tailwind classes for the wrapper (layout, margin, etc.)
 *
 * How to reuse in other projects:
 *   1. Copy this file and JobCard.types.ts.
 *   2. Adjust the Job import to your own job type, or adapt the props to
 *      accept individual fields instead of a whole object.
 *   3. The copy-to-clipboard logic is self-contained and can be extracted
 *      into a useCopyToClipboard hook if needed elsewhere.
 *
 * Styling: Tailwind CSS. Swap class names if you use a different utility
 * framework. No external icon library — uses inline SVG paths.
 */

import { useState } from "react";
import type { JobCardProps } from "./JobCard.types";

/* ------------------------------------------------------------------ */
/* Copy-to-clipboard helper                                             */
/* ------------------------------------------------------------------ */

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);

  async function handleCopy(e: React.MouseEvent) {
    /* Stop the click from bubbling up to the card's onClick */
    e.stopPropagation();
    await navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  return (
    <button
      onClick={handleCopy}
      aria-label={`Copy "${text}"`}
      title="Copy to clipboard"
      className="ml-1 inline-flex items-center text-neutral-400 hover:text-brand transition-colors focus-visible:ring-1 focus-visible:ring-brand rounded"
    >
      {copied ? (
        /* Checkmark — signals success */
        <svg
          xmlns="http://www.w3.org/2000/svg"
          className="h-4 w-4 text-green-500"
          viewBox="0 0 20 20"
          fill="currentColor"
          aria-hidden="true"
        >
          <path
            fillRule="evenodd"
            d="M16.707 5.293a1 1 0 00-1.414 0L8 12.586 4.707 9.293a1 1 0 00-1.414 1.414l4 4a1 1 0 001.414 0l8-8a1 1 0 000-1.414z"
            clipRule="evenodd"
          />
        </svg>
      ) : (
        /* Clipboard icon */
        <svg
          xmlns="http://www.w3.org/2000/svg"
          className="h-4 w-4"
          viewBox="0 0 20 20"
          fill="currentColor"
          aria-hidden="true"
        >
          <path d="M8 3a1 1 0 011-1h2a1 1 0 110 2H9a1 1 0 01-1-1z" />
          <path d="M6 3a2 2 0 00-2 2v11a2 2 0 002 2h8a2 2 0 002-2V5a2 2 0 00-2-2 3 3 0 01-3 3H9a3 3 0 01-3-3z" />
        </svg>
      )}
    </button>
  );
}

/* ------------------------------------------------------------------ */
/* Work mode badge                                                      */
/* ------------------------------------------------------------------ */

const workModeStyles: Record<string, string> = {
  remote: "bg-green-100 text-green-700",
  hybrid: "bg-yellow-100 text-yellow-700",
  onsite: "bg-neutral-100 text-neutral-600",
};

function WorkModeBadge({ mode }: { mode: string }) {
  return (
    <span
      className={`inline-block px-2 py-0.5 rounded text-xs font-medium capitalize ${
        workModeStyles[mode] ?? workModeStyles.onsite
      }`}
    >
      {mode}
    </span>
  );
}

/* ------------------------------------------------------------------ */
/* JobCard                                                              */
/* ------------------------------------------------------------------ */

export default function JobCard({
  job,
  onClick,
  compact = false,
  className = "",
}: JobCardProps) {
  const hasSalary = job.salary != null;
  const salaryText = hasSalary
    ? `${job.salary!.currency} ${job.salary!.min.toLocaleString()}–${job.salary!.max.toLocaleString()} / ${job.salary!.period}`
    : null;

  return (
    <article
      onClick={() => onClick?.(job)}
      className={[
        "bg-white border border-neutral-200 rounded-lg p-4 group",
        "hover:border-neutral-300 hover:shadow-sm transition-shadow",
        onClick ? "cursor-pointer" : "",
        job.seen ? "opacity-60" : "",
        className,
      ]
        .filter(Boolean)
        .join(" ")}
      aria-label={`Job: ${job.title} at ${job.company}`}
    >
      {/* Header row: title + seen indicator */}
      <div className="flex items-start justify-between gap-2">
        <h2 className="text-base font-semibold text-neutral-900 leading-snug flex items-center gap-1">
          {job.title}
          <CopyButton text={job.title} />
        </h2>
        {job.seen && (
          <span className="shrink-0 text-xs text-neutral-400 mt-0.5">
            Seen
          </span>
        )}
      </div>

      {/* Company + location row */}
      <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-neutral-600">
        <span className="flex items-center gap-1 font-medium">
          {job.company}
          <CopyButton text={job.company} />
        </span>
        <span className="text-neutral-400" aria-hidden="true">
          ·
        </span>
        <span>{job.location}</span>
        <WorkModeBadge mode={job.workMode} />
      </div>

      {/* Salary (shown only when present) */}
      {salaryText && (
        <p className="mt-1 text-sm text-neutral-500 flex items-center gap-1">
          {salaryText}
          <CopyButton text={salaryText} />
        </p>
      )}

      {/* Description preview */}
      {!compact && (
        <p
          className="mt-3 text-sm text-neutral-700 line-clamp-3 leading-relaxed"
          title={job.description}
        >
          {job.description}
        </p>
      )}

      {/* Tag chips */}
      {job.tags.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-1.5">
          {job.tags.map((tag) => (
            <span
              key={tag}
              className="inline-block px-2 py-0.5 bg-neutral-100 text-neutral-600 text-xs rounded font-mono"
            >
              {tag}
            </span>
          ))}
        </div>
      )}

      {/* Footer row: posting link + date */}
      <div className="mt-3 flex items-center justify-between text-xs text-neutral-400">
        <a
          href={job.postingUrl}
          target="_blank"
          rel="noopener noreferrer"
          onClick={(e) => e.stopPropagation()}
          className="text-brand hover:underline"
        >
          View original posting ↗
        </a>
        <time dateTime={job.postedAt}>
          {new Date(job.postedAt).toLocaleDateString(undefined, {
            year: "numeric",
            month: "short",
            day: "numeric",
          })}
        </time>
      </div>
    </article>
  );
}
