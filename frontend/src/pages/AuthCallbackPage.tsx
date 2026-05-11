/**
 * AuthCallbackPage — route "/auth/callback".
 *
 * This page is the OAuth redirect target. LinkedIn sends the user back here
 * with a "code" query parameter after they approve the consent screen.
 *
 * Flow:
 *   1. Read the "code" from the URL search params.
 *   2. POST it to the backend's /auth/linkedin/callback endpoint.
 *   3. Backend exchanges the code with LinkedIn for tokens, creates/fetches the
 *      user, and returns a JWT.
 *   4. Store the JWT and user in auth state via login().
 *   5. Redirect to the feed.
 *
 * Error handling:
 *   - Missing code: show a clear message (user might have cancelled consent)
 *   - Backend exchange failure: show error with a retry link
 */

import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { exchangeLinkedInCode } from "@/services/auth";
import { useAuth } from "@/hooks/useAuth";

type Status = "loading" | "error" | "success";

export default function AuthCallbackPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { login } = useAuth();
  const [status, setStatus] = useState<Status>("loading");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    const code = searchParams.get("code");
    const oauthError = searchParams.get("error");

    if (oauthError) {
      /* LinkedIn returned an error — usually "user_cancelled_login" */
      setErrorMessage(
        oauthError === "user_cancelled_login"
          ? "You cancelled the LinkedIn sign-in. You can try again below."
          : `LinkedIn returned an error: ${oauthError}`
      );
      setStatus("error");
      return;
    }

    if (!code) {
      setErrorMessage(
        "No authorisation code found in the callback URL. Please try signing in again."
      );
      setStatus("error");
      return;
    }

    let cancelled = false;

    async function handleCallback() {
      const result = await exchangeLinkedInCode(code!);

      if (cancelled) return;

      if (!result) {
        setErrorMessage(
          "Failed to complete sign-in. The authorisation code may have expired. Please try again."
        );
        setStatus("error");
        return;
      }

      login(result.token, result.user);
      setStatus("success");

      /* Small delay so the user sees the success state before redirect */
      setTimeout(() => {
        if (!cancelled) navigate("/", { replace: true });
      }, 800);
    }

    handleCallback();
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="flex flex-col items-center justify-center py-24 text-center">
      {status === "loading" && (
        <>
          {/* Minimal spinner using CSS animation — no library needed */}
          <div
            className="h-8 w-8 rounded-full border-2 border-neutral-200 border-t-brand animate-spin"
            role="status"
            aria-label="Completing sign-in"
          />
          <p className="mt-4 text-sm text-neutral-500">
            Completing sign-in with LinkedIn…
          </p>
        </>
      )}

      {status === "success" && (
        <>
          <div className="h-10 w-10 rounded-full bg-green-100 flex items-center justify-center">
            <svg
              xmlns="http://www.w3.org/2000/svg"
              className="h-5 w-5 text-green-600"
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
          </div>
          <p className="mt-4 text-sm font-medium text-neutral-700">
            Signed in successfully. Redirecting…
          </p>
        </>
      )}

      {status === "error" && (
        <>
          <div className="h-10 w-10 rounded-full bg-red-100 flex items-center justify-center">
            <svg
              xmlns="http://www.w3.org/2000/svg"
              className="h-5 w-5 text-red-600"
              viewBox="0 0 20 20"
              fill="currentColor"
              aria-hidden="true"
            >
              <path
                fillRule="evenodd"
                d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-11a1 1 0 10-2 0v4a1 1 0 102 0V7zm-1 8a1 1 0 100-2 1 1 0 000 2z"
                clipRule="evenodd"
              />
            </svg>
          </div>
          <p className="mt-4 text-sm text-neutral-700">{errorMessage}</p>
          <a
            href="/"
            className="mt-4 text-sm text-brand hover:underline"
          >
            Go back to the feed
          </a>
        </>
      )}
    </div>
  );
}
