/**
 * Pattern: Vite configuration with path alias
 * Why: Replaces relative import chains (../../components) with clean @/components imports.
 *      The alias must be kept in sync with tsconfig.json "paths" so TypeScript and the
 *      bundler agree on module resolution.
 * Reference: https://vitejs.dev/config/shared-options.html#resolve-alias
 */

import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import path from "path";

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "src"),
    },
  },
  server: {
    port: 5173,
    /* Proxy API calls to the backend during local development so the browser
       never needs to deal with CORS in dev mode. */
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
});
