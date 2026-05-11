/**
 * REUSABILITY
 * -----------
 * What it does:
 *   Provides the persistent application shell: a top navigation bar with the
 *   app name and auth-aware links, and a centred main content area. Uses
 *   React Router's <Outlet> so any nested route renders inside the shell
 *   without duplicating the header.
 *
 * Props:
 *   None — the component reads auth state via useAuth() and renders child
 *   routes via <Outlet />.
 *
 * How to reuse in other projects:
 *   1. Copy this file and replace useAuth with your own auth hook.
 *   2. Update the nav links for your route structure.
 *   3. The max-w-feed constraint (defined in tailwind.config.ts) keeps line
 *      lengths readable — adjust to taste.
 */

import { Link, NavLink, Outlet } from "react-router-dom";
import { useAuth } from "@/hooks/useAuth";
import { initiateLinkedInAuth } from "@/services/auth";

export default function Layout() {
  const { user, isAuthenticated, isLoading, logout } = useAuth();

  return (
    <div className="min-h-screen bg-neutral-50">
      {/* ---- Navigation bar ---- */}
      <header className="sticky top-0 z-10 bg-white border-b border-neutral-200">
        <nav
          className="mx-auto max-w-feed px-4 py-3 flex items-center justify-between"
          aria-label="Main navigation"
        >
          {/* Brand */}
          <Link
            to="/"
            className="text-base font-semibold text-neutral-900 hover:text-brand transition-colors"
          >
            Scout Buddy
          </Link>

          {/* Nav links — only shown once we know the auth state */}
          {!isLoading && (
            <div className="flex items-center gap-4 text-sm">
              <NavLink
                to="/"
                end
                className={({ isActive }) =>
                  isActive
                    ? "text-brand font-medium"
                    : "text-neutral-600 hover:text-neutral-900 transition-colors"
                }
              >
                Feed
              </NavLink>

              {isAuthenticated && (
                <NavLink
                  to="/preferences"
                  className={({ isActive }) =>
                    isActive
                      ? "text-brand font-medium"
                      : "text-neutral-600 hover:text-neutral-900 transition-colors"
                  }
                >
                  Preferences
                </NavLink>
              )}

              {isAuthenticated ? (
                <div className="flex items-center gap-3">
                  {user?.avatarUrl && (
                    <img
                      src={user.avatarUrl}
                      alt={user.name}
                      className="h-7 w-7 rounded-full object-cover border border-neutral-200"
                    />
                  )}
                  <span className="text-neutral-600 hidden sm:inline">
                    {user?.name}
                  </span>
                  <button
                    onClick={() => logout()}
                    className="text-neutral-500 hover:text-neutral-900 transition-colors"
                  >
                    Sign out
                  </button>
                </div>
              ) : (
                <button
                  onClick={initiateLinkedInAuth}
                  className="px-3 py-1.5 bg-brand text-white text-sm font-medium rounded-md hover:bg-brand-dark transition-colors"
                >
                  Sign in with LinkedIn
                </button>
              )}
            </div>
          )}
        </nav>
      </header>

      {/* ---- Main content ---- */}
      <main className="mx-auto max-w-feed px-4 py-8">
        <Outlet />
      </main>
    </div>
  );
}
