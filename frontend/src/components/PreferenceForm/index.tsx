/**
 * REUSABILITY
 * -----------
 * What it does:
 *   A controlled form for editing job search preferences. Users can specify
 *   target job titles, desired skills, preferred locations, work mode, and a
 *   minimum salary. On submit, calls the onSave callback with the updated
 *   preferences object so the parent (PreferencesPage) can call the API.
 *
 * Props:
 *   initialValues — existing preferences to pre-populate the form
 *   onSave        — async callback receiving the submitted JobPreference data
 *   isSaving      — shows a loading state on the submit button while the
 *                   parent is persisting the changes
 *
 * How to reuse in other projects:
 *   1. Copy this file. Adjust the JobPreference import to your own type.
 *   2. The tag-input pattern (comma-separated values → array) can be extracted
 *      to a reusable TagInput component if needed in other forms.
 *   3. Styling is plain Tailwind; no form library dependency.
 */

import { useState, type FormEvent } from "react";
import type { JobPreference } from "@/types/job";

interface PreferenceFormProps {
  initialValues?: Partial<JobPreference>;
  onSave: (values: Omit<JobPreference, "id" | "userId" | "updatedAt">) => Promise<void>;
  isSaving?: boolean;
}

/* ------------------------------------------------------------------ */
/* Helpers                                                              */
/* ------------------------------------------------------------------ */

/** Convert a comma-separated string to a trimmed, non-empty string array */
function toArray(value: string): string[] {
  return value
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
}

/** Convert an array back to a comma-separated display string */
function fromArray(arr: string[]): string {
  return arr.join(", ");
}

/* ------------------------------------------------------------------ */
/* Form field component — keeps the JSX tidy                           */
/* ------------------------------------------------------------------ */

function Field({
  label,
  hint,
  children,
}: {
  label: string;
  hint?: string;
  children: React.ReactNode;
}) {
  return (
    <div className="space-y-1">
      <label className="block text-sm font-medium text-neutral-700">
        {label}
      </label>
      {hint && <p className="text-xs text-neutral-400">{hint}</p>}
      {children}
    </div>
  );
}

const inputClass =
  "w-full rounded-md border border-neutral-300 px-3 py-2 text-sm text-neutral-900 placeholder-neutral-400 focus:border-brand focus:outline-none focus:ring-1 focus:ring-brand";

/* ------------------------------------------------------------------ */
/* PreferenceForm                                                       */
/* ------------------------------------------------------------------ */

export default function PreferenceForm({
  initialValues = {},
  onSave,
  isSaving = false,
}: PreferenceFormProps) {
  const [targetTitles, setTargetTitles] = useState(
    fromArray(initialValues.targetTitles ?? [])
  );
  const [desiredSkills, setDesiredSkills] = useState(
    fromArray(initialValues.desiredSkills ?? [])
  );
  const [preferredLocations, setPreferredLocations] = useState(
    fromArray(initialValues.preferredLocations ?? [])
  );
  const [preferredWorkMode, setPreferredWorkMode] = useState<
    JobPreference["preferredWorkMode"]
  >(initialValues.preferredWorkMode ?? "any");
  const [minimumSalary, setMinimumSalary] = useState(
    initialValues.minimumSalary?.toString() ?? ""
  );
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);

    try {
      await onSave({
        targetTitles: toArray(targetTitles),
        desiredSkills: toArray(desiredSkills),
        preferredLocations: toArray(preferredLocations),
        preferredWorkMode,
        minimumSalary: minimumSalary ? parseInt(minimumSalary, 10) : undefined,
      });
    } catch {
      setError("Failed to save preferences. Please try again.");
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-6 max-w-prose">
      <Field
        label="Target job titles"
        hint="Comma-separated. e.g. Senior Software Engineer, Staff Engineer"
      >
        <input
          type="text"
          value={targetTitles}
          onChange={(e) => setTargetTitles(e.target.value)}
          placeholder="Senior Software Engineer, Staff Engineer"
          className={inputClass}
        />
      </Field>

      <Field
        label="Desired skills"
        hint="Technologies and tools you want to use. e.g. Python, TypeScript, Kubernetes"
      >
        <input
          type="text"
          value={desiredSkills}
          onChange={(e) => setDesiredSkills(e.target.value)}
          placeholder="Python, TypeScript, Kubernetes"
          className={inputClass}
        />
      </Field>

      <Field
        label="Preferred locations"
        hint='City names or "remote". e.g. San Francisco, New York, remote'
      >
        <input
          type="text"
          value={preferredLocations}
          onChange={(e) => setPreferredLocations(e.target.value)}
          placeholder="San Francisco, remote"
          className={inputClass}
        />
      </Field>

      <Field label="Work mode">
        <select
          value={preferredWorkMode}
          onChange={(e) =>
            setPreferredWorkMode(
              e.target.value as JobPreference["preferredWorkMode"]
            )
          }
          className={inputClass}
        >
          <option value="any">Any</option>
          <option value="remote">Remote only</option>
          <option value="hybrid">Hybrid</option>
          <option value="onsite">On-site only</option>
        </select>
      </Field>

      <Field
        label="Minimum salary (yearly, your local currency)"
        hint="Leave blank to see all salary ranges."
      >
        <input
          type="number"
          value={minimumSalary}
          onChange={(e) => setMinimumSalary(e.target.value)}
          placeholder="e.g. 120000"
          min={0}
          className={inputClass}
        />
      </Field>

      {/* Inline error */}
      {error && (
        <p className="text-sm text-red-600" role="alert">
          {error}
        </p>
      )}

      <button
        type="submit"
        disabled={isSaving}
        className="px-5 py-2 bg-brand text-white text-sm font-medium rounded-md hover:bg-brand-dark transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
      >
        {isSaving ? "Saving…" : "Save preferences"}
      </button>
    </form>
  );
}
