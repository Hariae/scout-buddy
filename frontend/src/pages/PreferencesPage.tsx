/**
 * PreferencesPage — route "/preferences".
 *
 * Responsibilities:
 *   - Load existing preferences from the backend
 *   - Render PreferenceForm pre-populated with the current values
 *   - POST/PUT the updated values back to the backend on form submit
 *   - Redirect unauthenticated users to the feed (where they see the login prompt)
 */

import { useState, useEffect } from "react";
import { Navigate } from "react-router-dom";
import { useAuth } from "@/hooks/useAuth";
import PreferenceForm from "@/components/PreferenceForm";
import apiClient from "@/services/api";
import type { JobPreference } from "@/types/job";

export default function PreferencesPage() {
  const { isAuthenticated, isLoading: authLoading, user } = useAuth();
  const [preferences, setPreferences] = useState<Partial<JobPreference>>({});
  const [isFetching, setIsFetching] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [fetchError, setFetchError] = useState<string | null>(null);

  /* Load existing preferences once the user is authenticated */
  useEffect(() => {
    if (!isAuthenticated) {
      setIsFetching(false);
      return;
    }

    let cancelled = false;

    async function loadPreferences() {
      try {
        const { data } =
          await apiClient.get<JobPreference>("/preferences/me");
        if (!cancelled) {
          setPreferences(data);
        }
      } catch {
        if (!cancelled) {
          /* 404 just means no preferences saved yet — that's fine */
          setFetchError(null);
        }
      } finally {
        if (!cancelled) setIsFetching(false);
      }
    }

    loadPreferences();
    return () => {
      cancelled = true;
    };
  }, [isAuthenticated]);

  /* Redirect unauthenticated users */
  if (!authLoading && !isAuthenticated) {
    return <Navigate to="/" replace />;
  }

  async function handleSave(
    values: Omit<JobPreference, "id" | "userId" | "updatedAt">
  ) {
    setIsSaving(true);
    setSaved(false);

    try {
      await apiClient.put("/preferences/me", values);
      setPreferences((prev) => ({ ...prev, ...values }));
      setSaved(true);
      /* Clear the success message after 3 seconds */
      setTimeout(() => setSaved(false), 3000);
    } finally {
      setIsSaving(false);
    }
  }

  if (authLoading || isFetching) {
    return (
      <div className="space-y-4 animate-pulse max-w-prose">
        <div className="h-5 bg-neutral-200 rounded w-1/3" />
        <div className="h-9 bg-neutral-200 rounded" />
        <div className="h-9 bg-neutral-200 rounded" />
        <div className="h-9 bg-neutral-200 rounded" />
      </div>
    );
  }

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-xl font-semibold text-neutral-900">
          Job Preferences
        </h1>
        <p className="mt-1 text-sm text-neutral-500">
          These preferences guide the AI engine when ranking jobs for{" "}
          <span className="font-medium">{user?.name}</span>.
        </p>
      </div>

      {fetchError && (
        <p className="mb-4 text-sm text-red-600" role="alert">
          {fetchError}
        </p>
      )}

      {saved && (
        <p className="mb-4 text-sm text-green-600 font-medium" role="status">
          Preferences saved successfully.
        </p>
      )}

      <PreferenceForm
        initialValues={preferences}
        onSave={handleSave}
        isSaving={isSaving}
      />
    </div>
  );
}
