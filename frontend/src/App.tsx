/**
 * Pattern: Centralised route definitions
 * Why: Keeping all routes in one file gives a single source of truth for the
 *      URL structure of the application. It also makes it easy to add route
 *      guards later (e.g. redirect to /auth/callback if not logged in) without
 *      hunting through nested component trees.
 * Reference: https://reactrouter.com/en/main/components/routes
 */

import { Routes, Route, Navigate } from "react-router-dom";

import Layout from "@/components/Layout";
import FeedPage from "@/pages/FeedPage";
import PreferencesPage from "@/pages/PreferencesPage";
import AuthCallbackPage from "@/pages/AuthCallbackPage";

/**
 * App — root routing component.
 *
 * Route map:
 *   /                  Job feed (main page)
 *   /preferences       Preference form where users tune job criteria
 *   /auth/callback     Landing page after LinkedIn OAuth redirect
 *
 * The Layout component wraps all routes so the header is always rendered.
 * The wildcard route at the bottom redirects unknown paths to the feed.
 */
export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<FeedPage />} />
        <Route path="/preferences" element={<PreferencesPage />} />
        <Route path="/auth/callback" element={<AuthCallbackPage />} />
        {/* Redirect any unknown path back to the feed */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
