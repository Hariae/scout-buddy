/**
 * Pattern: Application entry point with global providers
 * Why: Wrapping the app in QueryClientProvider and BrowserRouter at the root
 *      means every component in the tree can use React Query hooks and
 *      React Router hooks without additional wiring. This is the standard
 *      provider composition pattern for React SPA applications.
 * References:
 *   - https://tanstack.com/query/latest/docs/framework/react/quick-start
 *   - https://reactrouter.com/en/main/start/tutorial
 */

import React from "react";
import ReactDOM from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter } from "react-router-dom";

import App from "@/App";
import { AuthProvider } from "@/hooks/useAuth";
import "@/index.css";

/* One QueryClient per application — holds the server-state cache.
   staleTime: 60s means data is considered fresh for 1 minute after fetch,
   which reduces redundant network calls when the user navigates between pages. */
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 60_000,
      retry: 1,
    },
  },
});

const rootElement = document.getElementById("root");
if (!rootElement) {
  throw new Error("Root element #root not found in index.html");
}

ReactDOM.createRoot(rootElement).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        {/* AuthProvider must be inside BrowserRouter so it can use navigate()
            if we ever need to redirect on auth events */}
        <AuthProvider>
          <App />
        </AuthProvider>
      </BrowserRouter>
    </QueryClientProvider>
  </React.StrictMode>
);
