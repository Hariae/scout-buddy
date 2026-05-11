# Frontend — Claude Agent Context

This document is the authoritative reference for Claude Code when working inside
`/workspace/scout-buddy/frontend/`. Read it before modifying any file.

---

## Architecture Overview

The frontend is a React + TypeScript SPA built with Vite. It talks exclusively
to the **backend** REST API — it never calls the AI engine or LinkedIn directly.

### Component Hierarchy (ASCII)

```
<BrowserRouter>                         react-router-dom
  <QueryClientProvider>                 TanStack React Query cache
    <AuthProvider>                      src/hooks/useAuth.ts
      <App>                             src/App.tsx  — route definitions
        <Layout>                        src/components/Layout/
          <header>                        nav bar, auth-aware links
          <main>
            /              → <FeedPage>          src/pages/FeedPage.tsx
            /preferences   → <PreferencesPage>   src/pages/PreferencesPage.tsx
            /auth/callback → <AuthCallbackPage>  src/pages/AuthCallbackPage.tsx
          </main>
        </Layout>
      </App>
    </AuthProvider>
  </QueryClientProvider>
</BrowserRouter>
```

Data flow for the job feed:

```
FeedPage
  └── useJobs()              (src/hooks/useJobs.ts)
        └── getJobs()        (src/services/jobs.ts)
              └── apiClient  (src/services/api.ts) → GET /api/jobs
```

---

## State Management Strategy

### Server state — TanStack React Query

All data that lives on the backend is managed by React Query. This covers:

- Job listings (`useJobs`)
- Individual job details
- User preferences (fetched directly in PreferencesPage with useState + useEffect
  for now; can be promoted to a `usePreferences` hook when the query is reused)

React Query handles caching, background re-fetching, stale-while-revalidate,
and loading/error states. Default `staleTime` is 60 seconds (set in `main.tsx`).

**Do not** put server data into `useState` unless it is transient UI state
(e.g. which page number the user is on).

Reference: https://tanstack.com/query/latest/docs/framework/react/overview

### Auth state — React context

Authentication is global and synchronous — every component in the tree needs to
know immediately whether the user is logged in. A React context (`AuthProvider`
in `src/hooks/useAuth.ts`) holds the `User` object and JWT. The JWT is kept in
module memory (never `localStorage`) to reduce XSS exposure.

Consume via:
```tsx
const { user, isAuthenticated, login, logout } = useAuth();
```

### Local UI state — useState / useReducer

Form field values, open/closed toggles, pagination page number, and other UI
state that never needs to be shared belong in component-local `useState`.

---

## Folder Structure

```
frontend/
├── index.html               HTML entry point
├── package.json
├── tsconfig.json            TypeScript — strict mode + @/* path alias
├── vite.config.ts           Vite — @/ alias, dev proxy to backend
├── tailwind.config.ts       Minimal neutral theme
├── postcss.config.js
└── src/
    ├── main.tsx             Entry — mounts React with providers
    ├── App.tsx              Route definitions
    ├── index.css            Tailwind directives + global resets
    ├── types/
    │   ├── job.ts           Job, JobPreference, JobMatch
    │   ├── user.ts          User, AuthState
    │   └── api.ts           ApiResponse<T>, PaginatedResponse<T>
    ├── services/
    │   ├── api.ts           Axios instance, auth token management
    │   ├── jobs.ts          getJobs(), getJobById(), markJobSeen()
    │   └── auth.ts          getMe(), initiateLinkedInAuth(), exchangeLinkedInCode()
    ├── hooks/
    │   ├── useJobs.ts       React Query hook for job feed
    │   └── useAuth.tsx      Auth context + hook (exports AuthProvider + useAuth)
    ├── components/
    │   ├── JobCard/
    │   │   ├── index.tsx         Job card with copy-to-clipboard
    │   │   └── JobCard.types.ts  JobCardProps interface
    │   ├── JobFeed/
    │   │   └── index.tsx         Scrollable list, skeleton, empty state
    │   ├── Layout/
    │   │   └── index.tsx         Nav bar + <Outlet> shell
    │   └── PreferenceForm/
    │       └── index.tsx         Controlled preference form
    └── pages/
        ├── FeedPage.tsx          /
        ├── PreferencesPage.tsx   /preferences
        └── AuthCallbackPage.tsx  /auth/callback
```

---

## Component Reusability Guidelines

Every component file begins with a `REUSABILITY` comment block that describes:

1. **What it does** — one sentence, plain English.
2. **Props** — list each prop, its type, and what it does.
3. **How to reuse in other projects** — steps to extract and adapt it.

Rules:
- Components must not import from `pages/`. They can import from `types/`,
  `services/`, and other `components/`.
- If a component needs data, inject it via props. Let pages and hooks own
  fetching. Exception: hooks are allowed inside components when the component
  is the only consumer.
- Keep Tailwind classes in the component file, not in a separate CSS file.
  This makes it easy to see all styling at a glance.
- Avoid `any`. Use the types in `src/types/` or define a local interface.

---

## How to Add a New Page

1. Create `src/pages/MyNewPage.tsx`.
2. Add a route in `src/App.tsx`:
   ```tsx
   <Route path="/my-new-page" element={<MyNewPage />} />
   ```
3. Add a `<NavLink>` in `src/components/Layout/index.tsx` if the page should
   appear in the nav bar.
4. If the page fetches data, create a hook in `src/hooks/useMyData.ts` that
   wraps a service call in `useQuery`.

## How to Add a New Feature

1. Add or extend types in `src/types/`.
2. Add the service function (HTTP call) in the appropriate `src/services/` file.
3. Create or extend a hook in `src/hooks/` that wraps the service in `useQuery`
   or `useMutation`.
4. Build the component(s) in `src/components/`.
5. Wire everything together in the relevant page.

---

## Environment Variables

All env vars must be prefixed with `VITE_` to be accessible in browser code.
Create a `.env.local` file (never commit it):

```
VITE_API_BASE_URL=http://localhost:8000/api
```

Read them in code via `import.meta.env.VITE_API_BASE_URL`.

---

## Development Commands

These will be added once `npm install` has been run in this directory:

```bash
npm run dev        # Start Vite dev server at http://localhost:5173
npm run build      # Type-check + production bundle
npm run typecheck  # Type-check only (no emit)
npm run preview    # Preview the production build locally
```

Run commands from within `frontend/`, not the repo root.

---

## Reference Links

| Topic | URL |
|---|---|
| Vite | https://vitejs.dev/guide/ |
| TanStack Query | https://tanstack.com/query/latest/docs/framework/react/overview |
| React Router v6 | https://reactrouter.com/en/main/start/overview |
| Tailwind CSS | https://tailwindcss.com/docs/utility-first |
| Axios | https://axios-http.com/docs/intro |
| TypeScript strict mode | https://www.typescriptlang.org/tsconfig#strict |
