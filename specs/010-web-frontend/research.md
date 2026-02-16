# Research: 010-web-frontend

**Date**: 2026-02-16 | **Feature**: Web Frontend for Course Companion FTE

## Research Questions & Findings

### RQ-1: Next.js Version & App Router Strategy

**Decision**: Next.js 14 with App Router (not Pages Router)

**Rationale**: App Router is the recommended architecture from Next.js 14+. It provides React Server Components for SEO-relevant pages (landing, course catalog), streaming SSR, and built-in layouts for shared UI shells. The course-companion use case benefits from server-side rendering for public pages (SEO) and client-side interactivity for authenticated pages (quizzes, dashboard).

**Alternatives Considered**:
- Pages Router: Stable but legacy; lacks Server Components and streaming
- Remix: Strong data loading patterns but smaller ecosystem for component libraries
- Vite + React SPA: No SSR/SEO benefits; worse initial load for public pages

---

### RQ-2: Authentication Pattern (Next.js + FastAPI)

**Decision**: Custom JWT flow with HTTP-only cookies + Next.js middleware

**Rationale**: The existing FastAPI backend uses Bearer token auth via `Authorization` header (API key middleware in `backend/src/middleware/api_key_auth.py`). For the web frontend, we need:
1. A new `/auth/login` and `/auth/register` endpoint on the backend that issues JWTs for web users
2. Next.js middleware to intercept requests and check for valid JWT in HTTP-only cookie
3. Redirect unauthenticated users to login page for protected routes

The backend already has `get_current_user` dependency and `X-User-ID` header pattern for premium features. The web frontend will authenticate via JWT, and the API gateway/middleware will translate JWT claims into the `X-User-ID` header the backend expects.

**Alternatives Considered**:
- NextAuth.js: Overkill — no OAuth providers needed, adds complexity
- Supabase Auth: Would introduce additional dependency; backend already has user model
- Session-based auth: Less suitable for API-first architecture

**Open Item**: Backend needs new auth endpoints (`POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`). This is a prerequisite dependency.

---

### RQ-3: State Management & Data Fetching

**Decision**: TanStack Query (React Query) v5 for server state, React Context for UI state

**Rationale**:
- TanStack Query handles caching, refetching, pagination, and optimistic updates for all backend API calls
- Server Components use `prefetchQuery` + `HydrationBoundary` for SSR-hydrated data (public pages)
- Client Components use `useQuery`/`useMutation` for interactive data (quizzes, progress updates)
- Minimal UI state (theme, sidebar open/close) handled by React Context or Zustand

**Pattern**:
```
Server Component → prefetchQuery → dehydrate → HydrationBoundary
  └── Client Component → useQuery (instant, pre-hydrated)
```

**Alternatives Considered**:
- SWR: Simpler but lacks mutation support and devtools
- Redux Toolkit Query: Heavy; unnecessary for this scale
- Next.js native fetch: No client-side cache management

---

### RQ-4: UI Component Library

**Decision**: Shadcn/ui + Tailwind CSS v3 + Radix UI primitives

**Rationale**: Shadcn/ui provides copy-paste components (not a dependency) built on Radix UI. This gives full control over styling while providing accessible, production-quality components. Dark mode works out-of-box via CSS variables.

**Key Components per Page**:
| Page | Shadcn Components |
|------|-------------------|
| Landing | Card, Button, Badge, NavigationMenu |
| Course Overview | Card, Accordion, Badge, Separator, ScrollArea |
| Chapter Viewer | ScrollArea, Breadcrumb, Button, Sidebar, Sheet (mobile nav) |
| Quiz | RadioGroup, Card, Button, Progress, Alert |
| Dashboard | Card, Chart (recharts), Table, Tabs, Calendar |
| Profile | Form, Input, Select, Avatar, Badge |

**Alternatives Considered**:
- Material UI: Heavy bundle size, opinionated styling
- Chakra UI: Good but less flexible than Shadcn's copy-paste model
- Tailwind CSS v4: Too new, breaking changes from v3; ecosystem not ready

---

### RQ-5: Dark/Light Mode Implementation

**Decision**: `next-themes` with Tailwind `darkMode: 'class'`

**Rationale**:
- Set `darkMode: 'class'` in Tailwind config
- Wrap app in `<ThemeProvider attribute="class">` from next-themes
- Add `suppressHydrationWarning` to `<html>` tag to prevent hydration mismatch
- Shadcn/ui components automatically adapt via CSS variables
- Persist preference in localStorage (next-themes default)

**Implementation**:
1. `globals.css`: Define CSS variables for both `:root` and `.dark`
2. Theme toggle component using `useTheme()` hook
3. System preference detection with manual override

---

### RQ-6: Testing Strategy

**Decision**: Vitest (unit/component) + Playwright (E2E) + Testing Library

**Rationale**:
- **Vitest + jsdom**: Fast unit tests for hooks, utilities, and client components. Coverage threshold: 80%
- **Playwright**: E2E tests for full user journeys across all viewports (mobile 320px, tablet 768px, desktop 1280px)
- **@testing-library/react**: Component testing with user-centric queries

**Limitation**: Async Server Components (RSC) cannot be unit-tested with Vitest. These must be covered by Playwright E2E tests.

**Test Structure**:
```
frontend/
├── __tests__/
│   ├── unit/           # Vitest: hooks, utils, client components
│   ├── integration/    # Vitest: page-level component tests
│   └── e2e/            # Playwright: full user journeys
```

---

### RQ-7: Project Structure

**Decision**: Feature-based organization with route groups

**Rationale**: Next.js App Router route groups `(marketing)`, `(auth)`, `(app)` keep layouts separate:
- `(marketing)`: Public pages (landing, course catalog) — minimal layout, SSR
- `(auth)`: Login/register — centered card layout
- `(app)`: Authenticated pages — sidebar + header layout

Feature-based component folders (`course/`, `quiz/`, `dashboard/`) co-locate domain logic.

---

### RQ-8: Backend API Compatibility

**Decision**: Create a typed API client layer wrapping all 20 existing backend endpoints

**Rationale**: The backend already exposes comprehensive REST APIs:
- 16 Phase 1 endpoints (courses, chapters, navigation, quiz, progress, search, access)
- 3 Phase 2 premium endpoints (adaptive path, assessment, usage)
- 1 health endpoint

The frontend API client will:
1. Use `fetch` with typed request/response interfaces matching backend Pydantic schemas
2. Handle auth token injection via interceptor
3. Transform snake_case backend responses to camelCase for React conventions
4. Centralize error handling (401 → redirect to login, 403 → upgrade prompt)

**Note**: Backend needs new endpoints for web auth: `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`.

---

## Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Backend auth endpoints don't exist yet | Blocks login/register flows | Mock auth in frontend; create backend auth spec as dependency |
| RSC testing gap with Vitest | Lower unit test coverage | Compensate with Playwright E2E for server-rendered pages |
| Tailwind v4 migration pressure | Future rework | Stay on v3; migrate later when ecosystem stabilizes |
| JWT refresh token strategy | Session expiry UX | Implement silent refresh with 15min access / 7day refresh tokens |

## Dependencies

### Must Exist Before Frontend Implementation
1. **Backend Auth Endpoints**: `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh` — currently missing
2. **CORS Configuration**: Backend must allow frontend origin in `CORS_ORIGINS_STR`
3. **Backend Deployment**: API must be accessible for E2E tests

### Can Be Mocked During Development
1. Auth endpoints → use MSW (Mock Service Worker) or local mock server
2. R2 content → use local markdown fixtures
3. Progress data → use seeded test data
