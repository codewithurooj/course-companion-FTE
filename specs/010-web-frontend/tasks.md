# Tasks: Web Frontend for Course Companion FTE

**Input**: Design documents from `/specs/010-web-frontend/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Included — TDD is NON-NEGOTIABLE per constitution. Vitest for client components/hooks, Playwright for E2E/Server Components.

**Organization**: Tasks grouped by user story. Auth (US5) promoted before US2/US3/US4 since those require authentication.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Frontend**: `frontend/src/`, `frontend/__tests__/`
- **Config**: `frontend/` root (next.config.ts, vitest.config.ts, etc.)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Initialize Next.js project, install dependencies, configure tooling

- [ ] T001 Initialize Next.js 14 project with TypeScript, Tailwind CSS, ESLint, App Router, src directory at `frontend/` using `npx create-next-app@14 frontend --typescript --tailwind --eslint --app --src-dir --import-alias "@/*"`
- [ ] T002 Install runtime dependencies: `@tanstack/react-query`, `next-themes`, `react-markdown`, `remark-gfm`, `rehype-highlight` in `frontend/`
- [ ] T003 Install dev dependencies: `vitest`, `@vitejs/plugin-react`, `jsdom`, `@testing-library/react`, `@testing-library/jest-dom`, `@testing-library/user-event`, `@playwright/test`, `msw` in `frontend/`
- [ ] T004 [P] Initialize Shadcn/ui with New York style, Zinc base color, CSS variables enabled in `frontend/`
- [ ] T005 [P] Add core Shadcn/ui components: button, card, input, form, select, avatar, badge, separator, scroll-area, tabs, radio-group, progress, alert, accordion, breadcrumb, sidebar, sheet, navigation-menu, dropdown-menu, table, calendar, chart in `frontend/`
- [ ] T006 [P] Create Vitest config at `frontend/vitest.config.ts` with jsdom environment, @testing-library setup file at `frontend/__tests__/setup.ts`, path alias `@/*`, and 80% coverage thresholds
- [ ] T007 [P] Create Playwright config at `frontend/playwright.config.ts` with mobile (iPhone 13), tablet (iPad Mini), desktop (Chrome) projects and webServer pointing to `pnpm dev`
- [ ] T008 [P] Create environment variables file `frontend/.env.local` with `NEXT_PUBLIC_API_URL=http://localhost:8000` and `NEXT_PUBLIC_APP_NAME=Course Companion`
- [ ] T009 [P] Create MSW setup: request handlers at `frontend/src/mocks/handlers.ts` and browser/server workers at `frontend/src/mocks/browser.ts` and `frontend/src/mocks/server.ts` with mock responses for all backend endpoints per contracts/api-routes.md

**Checkpoint**: Project scaffolded, all tools configured, `pnpm dev` runs, `pnpm vitest` runs (0 tests)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**CRITICAL**: No user story work can begin until this phase is complete

- [ ] T010 Create TypeScript interfaces at `frontend/src/lib/api/types.ts` — all entities from data-model.md (User, Course, Chapter, Quiz, Progress, Streak, Search, Access, Auth types)
- [ ] T011 Create API client base at `frontend/src/lib/api/client.ts` — fetch wrapper with auth token injection (from cookie), snake_case→camelCase transform, centralized error handling (401→redirect, 403→upgrade prompt, 500→retry), and `NEXT_PUBLIC_API_URL` base
- [ ] T012 [P] Create utility functions at `frontend/src/lib/utils.ts` — `cn()` class merge helper (clsx + tailwind-merge), `formatDate()`, `formatDuration()`, `formatPercentage()`
- [ ] T013 [P] Create app constants at `frontend/src/lib/constants.ts` — route paths, query key factories, subscription tier labels, default pagination limits
- [ ] T014 Create TanStack Query provider at `frontend/src/providers/query-provider.tsx` — client-only wrapper with `QueryClient` defaults (staleTime, retry)
- [ ] T015 [P] Create theme provider at `frontend/src/providers/theme-provider.tsx` — wraps `next-themes` ThemeProvider with `attribute="class"`, `defaultTheme="system"`, `enableSystem`
- [ ] T016 Create root layout at `frontend/src/app/layout.tsx` — html tag with `suppressHydrationWarning`, global CSS import, QueryProvider + ThemeProvider wrapping children, meta tags
- [ ] T017 [P] Create global CSS at `frontend/src/app/globals.css` — Tailwind directives, Shadcn/ui CSS variables for light and dark themes (`:root` and `.dark`)
- [ ] T018 [P] Write unit tests for API client at `frontend/__tests__/unit/lib/api/client.test.ts` — test fetch wrapper, auth injection, camelCase transform, error handling (401, 403, 500)
- [ ] T019 [P] Write unit tests for utils at `frontend/__tests__/unit/lib/utils.test.ts` — test cn(), formatDate(), formatDuration(), formatPercentage()

**Checkpoint**: Foundation ready — API client tested, providers configured, root layout renders, `pnpm vitest` passes

---

## Phase 3: User Story 1 — Browse and Discover Courses (Priority: P1) MVP

**Goal**: Visitors can browse course catalog, view course details, and see chapter lists on public pages

**Independent Test**: Navigate to landing page → view catalog → click course → see overview with chapter list. No auth required.

**FRs covered**: FR-001, FR-002, FR-003, FR-004

### Tests for User Story 1

> **Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T020 [P] [US1] Write unit test for `useCourses` hook at `frontend/__tests__/unit/hooks/use-courses.test.ts` — test query key, data fetching with MSW, loading/error states, pagination params
- [ ] T021 [P] [US1] Write unit test for `CourseCard` component at `frontend/__tests__/unit/components/course/course-card.test.ts` — renders title, description, thumbnail, chapter count; click handler fires
- [ ] T022 [P] [US1] Write unit test for `ChapterListItem` component at `frontend/__tests__/unit/components/course/chapter-list-item.test.ts` — renders title, reading time, lock/free icon based on `isPremium`
- [ ] T023 [P] [US1] Write E2E test for course discovery flow at `frontend/__tests__/e2e/us1-browse-courses.spec.ts` — landing page loads with course cards, click card navigates to overview, overview shows chapter list with reading times

### Implementation for User Story 1

- [ ] T024 [P] [US1] Create courses API module at `frontend/src/lib/api/courses.ts` — `getCourses(offset, limit)`, `getCourse(id)`, `getCourseChapters(courseId)` functions calling backend endpoints
- [ ] T025 [P] [US1] Create chapters API module at `frontend/src/lib/api/chapters.ts` — `getChapter(id)`, `getChapterNavigation(id)` functions
- [ ] T026 [US1] Create TanStack Query hooks at `frontend/src/hooks/use-courses.ts` — `useCourses(offset, limit)`, `useCourse(id)`, `useCourseChapters(courseId)` with query key factories from constants
- [ ] T027 [P] [US1] Create `CourseCard` component at `frontend/src/components/course/course-card.tsx` — Shadcn Card with thumbnail (Image), title, description (truncated), chapter count Badge, reading time. Mobile-first responsive.
- [ ] T028 [P] [US1] Create `CourseCatalog` component at `frontend/src/components/course/course-catalog.tsx` — responsive grid of CourseCards (1 col mobile, 2 col tablet, 3 col desktop), loading skeleton state
- [ ] T029 [P] [US1] Create `ChapterListItem` component at `frontend/src/components/course/chapter-list-item.tsx` — title, order number, reading time Badge, premium lock icon, completed checkmark
- [ ] T030 [US1] Create marketing layout at `frontend/src/app/(marketing)/layout.tsx` — SiteHeader (logo, nav links: Courses, Login) + SiteFooter
- [ ] T031 [P] [US1] Create `SiteHeader` component at `frontend/src/components/layout/site-header.tsx` — responsive header with logo, nav links, mobile hamburger menu (Sheet)
- [ ] T032 [P] [US1] Create `SiteFooter` component at `frontend/src/components/layout/site-footer.tsx` — copyright, links
- [ ] T033 [US1] Create landing page at `frontend/src/app/(marketing)/page.tsx` — hero section with CTA, featured courses section using CourseCatalog (limit 6), SSR with prefetchQuery + HydrationBoundary
- [ ] T034 [US1] Create course catalog page at `frontend/src/app/(marketing)/courses/page.tsx` — full CourseCatalog with pagination, SSR with prefetchQuery + HydrationBoundary
- [ ] T035 [US1] Create course overview page at `frontend/src/app/(marketing)/courses/[slug]/page.tsx` — course header (title, description, thumbnail, stats), chapter list with ChapterListItems, enroll CTA, SSR with prefetchQuery

**Checkpoint**: Landing page shows courses, clicking a course shows overview with chapter list. `pnpm vitest` passes. E2E test passes on mobile + desktop.

---

## Phase 4: User Story 5 — Authenticate and Manage Account (Priority: P2, promoted)

**Goal**: Users can sign up, log in, manage profile, and maintain sessions. Auth gates access for US2/US3/US4.

**Independent Test**: Sign up → login → view profile → update name → see subscription tier. Auth persists across navigation.

**FRs covered**: FR-018, FR-019, FR-020, FR-021, FR-022, FR-023

**Why promoted**: Authentication is a blocking prerequisite for US2, US3, US4 (all authenticated pages).

### Tests for User Story 5

- [ ] T036 [P] [US5] Write unit test for `useAuth` hook at `frontend/__tests__/unit/hooks/use-auth.test.ts` — test login mutation, register mutation, logout, session check, token refresh
- [ ] T037 [P] [US5] Write unit test for `LoginForm` component at `frontend/__tests__/unit/components/auth/login-form.test.ts` — renders email/password inputs, submit button; validates required fields; shows error on invalid credentials
- [ ] T038 [P] [US5] Write unit test for `RegisterForm` component at `frontend/__tests__/unit/components/auth/register-form.test.ts` — renders name/email/password inputs; validates required fields, email format, password length
- [ ] T039 [P] [US5] Write E2E test for auth flow at `frontend/__tests__/e2e/us5-authentication.spec.ts` — register new account, redirect to dashboard, logout, login with credentials, session persists across page nav, unauthenticated user redirected from /dashboard to /login

### Implementation for User Story 5

- [ ] T040 [US5] Create auth API module at `frontend/src/lib/api/auth.ts` — `login(email, password)`, `register(email, password, displayName)`, `refreshToken()`, `logout()`, `getCurrentUser()` functions. Store JWT in HTTP-only cookie via response headers.
- [ ] T041 [US5] Create auth hooks at `frontend/src/hooks/use-auth.ts` — `useAuth()` returns `{ user, isAuthenticated, isLoading, login, register, logout }` using TanStack Query mutations + user query
- [ ] T042 [US5] Create Next.js middleware at `frontend/src/middleware.ts` — read JWT from cookie, protect `/(app)/*` routes by redirecting unauthenticated users to `/login`, allow `/(marketing)/*` and `/(auth)/*` routes
- [ ] T043 [US5] Create auth layout at `frontend/src/app/(auth)/layout.tsx` — centered card layout with logo
- [ ] T044 [P] [US5] Create `LoginForm` component at `frontend/src/components/auth/login-form.tsx` — Shadcn Form with email Input, password Input, submit Button, error Alert, "Sign Up" link
- [ ] T045 [P] [US5] Create `RegisterForm` component at `frontend/src/components/auth/register-form.tsx` — Shadcn Form with name Input, email Input, password Input, submit Button, error Alert, "Login" link
- [ ] T046 [US5] Create login page at `frontend/src/app/(auth)/login/page.tsx` — renders LoginForm, redirects to /dashboard on success
- [ ] T047 [US5] Create register page at `frontend/src/app/(auth)/register/page.tsx` — renders RegisterForm, redirects to /dashboard on success
- [ ] T048 [US5] Create app layout at `frontend/src/app/(app)/layout.tsx` — Shadcn Sidebar + header shell, user avatar dropdown (profile, logout), mobile responsive with Sheet
- [ ] T049 [P] [US5] Create `AppSidebar` component at `frontend/src/components/layout/app-sidebar.tsx` — navigation links (Dashboard, Courses, Profile), current course chapters (when in course context), user tier Badge
- [ ] T050 [P] [US5] Create `AppHeader` component at `frontend/src/components/layout/app-header.tsx` — breadcrumb, search input, user avatar DropdownMenu (Profile, Logout), mobile menu trigger
- [ ] T051 [US5] Create profile page at `frontend/src/app/(app)/profile/page.tsx` — profile header (avatar, name, tier badge), display name edit form, subscription status Card (tier, renewal date)

**Checkpoint**: Users can register, login, see protected app shell. Unauthenticated users redirected to /login. Profile page shows tier.

---

## Phase 5: User Story 2 — Learn Chapter Content (Priority: P1)

**Goal**: Authenticated users can read chapter content with navigation controls and progress tracking

**Independent Test**: Navigate to chapter → see formatted content → click Next/Previous → position indicator shows X of Y → chapter marks as completed

**FRs covered**: FR-005, FR-006, FR-007, FR-008, FR-028, FR-029

**Depends on**: Phase 4 (auth + app shell)

### Tests for User Story 2

- [ ] T052 [P] [US2] Write unit test for `useChapter` hook at `frontend/__tests__/unit/hooks/use-chapters.test.ts` — test chapter fetch, navigation fetch, progress mutation, access check query
- [ ] T053 [P] [US2] Write unit test for `ChapterContent` component at `frontend/__tests__/unit/components/course/chapter-content.test.ts` — renders markdown with headings, code blocks, images; shows loading skeleton
- [ ] T054 [P] [US2] Write unit test for `ChapterNavigation` component at `frontend/__tests__/unit/components/course/chapter-navigation.test.ts` — shows prev/next buttons, disables at boundaries, shows position "Chapter X of Y"
- [ ] T055 [P] [US2] Write unit test for `UpgradePrompt` component at `frontend/__tests__/unit/components/shared/upgrade-prompt.test.ts` — renders message, tier comparison, CTA button, dismiss
- [ ] T056 [P] [US2] Write E2E test for chapter reading flow at `frontend/__tests__/e2e/us2-chapter-viewer.spec.ts` — navigate to chapter, see formatted content, click Next Chapter, see updated position, complete last chapter shows completion indicator

### Implementation for User Story 2

- [ ] T057 [US2] Create chapter hooks at `frontend/src/hooks/use-chapters.ts` — `useChapter(id)`, `useChapterNavigation(id)`, `useMarkChapterComplete()` mutation with cache invalidation of progress queries
- [ ] T058 [US2] Create access API module at `frontend/src/lib/api/access.ts` — `checkAccess(chapterId)` function
- [ ] T059 [P] [US2] Create access hooks: add `useAccessCheck(chapterId)` to `frontend/src/hooks/use-chapters.ts` or create `frontend/src/hooks/use-access.ts`
- [ ] T060 [P] [US2] Create `ChapterContent` component at `frontend/src/components/course/chapter-content.tsx` — renders chapter markdown using react-markdown + remark-gfm + rehype-highlight, prose styling with Tailwind typography
- [ ] T061 [P] [US2] Create `ChapterNavigation` component at `frontend/src/components/course/chapter-navigation.tsx` — Previous/Next buttons with chapter titles, position indicator "Chapter X of Y", disabled states at first/last chapter
- [ ] T062 [P] [US2] Create `ChapterBreadcrumb` component at `frontend/src/components/course/chapter-breadcrumb.tsx` — Shadcn Breadcrumb: Home > Course Title > Chapter Title
- [ ] T063 [P] [US2] Create `TableOfContents` component at `frontend/src/components/course/table-of-contents.tsx` — Shadcn ScrollArea with chapter list, completed checkmarks, current chapter highlight, premium lock icons. Mobile: render in Sheet.
- [ ] T064 [P] [US2] Create `UpgradePrompt` component at `frontend/src/components/shared/upgrade-prompt.tsx` — Shadcn Alert with tier comparison, pricing, upgrade CTA button, dismiss handler
- [ ] T065 [US2] Create chapter viewer page at `frontend/src/app/(app)/courses/[slug]/chapters/[chapterId]/page.tsx` — layout: TOC sidebar (Sheet on mobile) + ChapterContent + ChapterNavigation. Access check: if denied, show UpgradePrompt. On scroll-to-bottom or explicit action, mark chapter completed via mutation.
- [ ] T066 [US2] Create progress API module at `frontend/src/lib/api/progress.ts` — `getProgress(userId)`, `getCourseProgress(userId, courseId)`, `updateChapterProgress(userId, chapterId, status)`, `getStreak(userId)`, `getActivity(userId)`

**Checkpoint**: Chapter viewer renders markdown, navigation works, access control enforced, progress updates on completion.

---

## Phase 6: User Story 3 — Take Interactive Quizzes (Priority: P1)

**Goal**: Users take quizzes with multiple choice questions, receive immediate graded feedback, can retake failed quizzes

**Independent Test**: Navigate to quiz → see questions → select answers → submit → see score, pass/fail, per-question feedback → retake if failed

**FRs covered**: FR-009, FR-010, FR-011, FR-012, FR-013

**Depends on**: Phase 4 (auth + app shell)

### Tests for User Story 3

- [ ] T067 [P] [US3] Write unit test for `useQuiz` hook at `frontend/__tests__/unit/hooks/use-quiz.test.ts` — test quiz fetch, submission mutation, result caching
- [ ] T068 [P] [US3] Write unit test for `QuizQuestion` component at `frontend/__tests__/unit/components/quiz/quiz-question.test.ts` — renders prompt, radio options, highlights selected answer, disables after submission
- [ ] T069 [P] [US3] Write unit test for `QuizResults` component at `frontend/__tests__/unit/components/quiz/quiz-results.test.ts` — shows score, pass/fail badge, per-question feedback (correct/wrong/explanation), retake button on fail
- [ ] T070 [P] [US3] Write E2E test for quiz flow at `frontend/__tests__/e2e/us3-quiz-experience.spec.ts` — navigate to quiz, answer questions, submit, see results with feedback, retake on fail

### Implementation for User Story 3

- [ ] T071 [US3] Create quiz API module at `frontend/src/lib/api/quizzes.ts` — `getQuiz(quizId)`, `submitQuiz(quizId, answers)`, `getQuizAttempts(userId, quizId)` functions
- [ ] T072 [US3] Create quiz hooks at `frontend/src/hooks/use-quiz.ts` — `useQuiz(quizId)`, `useSubmitQuiz()` mutation, `useQuizAttempts(userId, quizId)`. Submission invalidates progress queries.
- [ ] T073 [P] [US3] Create `AnswerOption` component at `frontend/src/components/quiz/answer-option.tsx` — Shadcn RadioGroup item with label, selection highlight ring, correct/wrong indicator (post-submit)
- [ ] T074 [P] [US3] Create `QuizQuestion` component at `frontend/src/components/quiz/quiz-question.tsx` — question prompt text, AnswerOption list, question number badge
- [ ] T075 [P] [US3] Create `QuizResults` component at `frontend/src/components/quiz/quiz-results.tsx` — score display (large number + percentage), pass/fail Badge, per-question feedback Cards (correct answer, user answer, explanation), retake Button (shown if failed)
- [ ] T076 [P] [US3] Create `QuizProgress` component at `frontend/src/components/quiz/quiz-progress.tsx` — Shadcn Progress bar showing answered/total questions
- [ ] T077 [US3] Create quiz page at `frontend/src/app/(app)/quizzes/[quizId]/page.tsx` — state machine: NOT_STARTED (show quiz intro) → IN_PROGRESS (show questions with QuizProgress) → SUBMITTED (show QuizResults). Handle partial submission warning (edge case). Save answers in component state.

**Checkpoint**: Quiz renders questions, answers selectable, submission returns graded results with feedback, retake works.

---

## Phase 7: User Story 4 — View Learning Dashboard (Priority: P2)

**Goal**: Users see personalized dashboard with progress, streaks, activity, and achievements

**Independent Test**: Login → navigate to dashboard → see course completion percentages, streak calendar, recent activity, aggregate stats

**FRs covered**: FR-014, FR-015, FR-016, FR-017

**Depends on**: Phase 4 (auth), Phase 5 (progress API module from US2)

### Tests for User Story 4

- [ ] T078 [P] [US4] Write unit test for `useProgress` hook at `frontend/__tests__/unit/hooks/use-progress.test.ts` — test progress fetch, streak fetch, activity fetch
- [ ] T079 [P] [US4] Write unit test for `CourseProgressCard` component at `frontend/__tests__/unit/components/dashboard/course-progress-card.test.ts` — renders course title, completion percentage, ring/bar chart, last accessed date
- [ ] T080 [P] [US4] Write unit test for `StreakCalendar` component at `frontend/__tests__/unit/components/dashboard/streak-calendar.test.ts` — renders heatmap grid, current streak number, longest streak, empty state
- [ ] T081 [P] [US4] Write unit test for `RecentActivity` component at `frontend/__tests__/unit/components/dashboard/recent-activity.test.ts` — renders activity items with type icon, title, course name, timestamp
- [ ] T082 [P] [US4] Write E2E test for dashboard flow at `frontend/__tests__/e2e/us4-dashboard.spec.ts` — login, navigate to dashboard, see progress cards, streak calendar, recent activity, aggregate stats

### Implementation for User Story 4

- [ ] T083 [US4] Create progress hooks at `frontend/src/hooks/use-progress.ts` — `useUserProgress(userId)`, `useStreak(userId)`, `useRecentActivity(userId)` with auto-refresh interval for real-time sync
- [ ] T084 [P] [US4] Create `CourseProgressCard` component at `frontend/src/components/dashboard/course-progress-card.tsx` — Shadcn Card with course title, circular progress ring (SVG) or Progress bar, completion %, last accessed, "Continue" link
- [ ] T085 [P] [US4] Create `StreakCalendar` component at `frontend/src/components/dashboard/streak-calendar.tsx` — grid-based heatmap (GitHub-style), current streak Badge, longest streak stat, empty state message. Use user's local timezone.
- [ ] T086 [P] [US4] Create `RecentActivity` component at `frontend/src/components/dashboard/recent-activity.tsx` — list of ActivityItems with type icon (chapter=book, quiz=check, course=play), title, course name, relative timestamp
- [ ] T087 [P] [US4] Create `StatsOverview` component at `frontend/src/components/dashboard/stats-overview.tsx` — aggregate cards: total chapters completed, average quiz score, courses enrolled, current streak
- [ ] T088 [US4] Create dashboard page at `frontend/src/app/(app)/dashboard/page.tsx` — layout: StatsOverview row at top, CourseProgressCards grid, StreakCalendar, RecentActivity. Loading skeletons while data fetches. Auto-refresh progress every 30s.

**Checkpoint**: Dashboard shows real-time progress, streaks, activity. Updates within 3s of chapter completion (SC-010).

---

## Phase 8: User Story 6 — Toggle Theme Preference (Priority: P3)

**Goal**: Users toggle dark/light mode, preference persists across sessions

**Independent Test**: Click theme toggle → UI switches immediately → refresh page → preference preserved

**FRs covered**: FR-024, FR-027

### Tests for User Story 6

- [ ] T089 [P] [US6] Write unit test for `ThemeToggle` component at `frontend/__tests__/unit/components/layout/theme-toggle.test.ts` — renders toggle button, clicking cycles light→dark→system, uses next-themes `useTheme()`
- [ ] T090 [P] [US6] Write E2E test for theme toggle at `frontend/__tests__/e2e/us6-theme-toggle.spec.ts` — click toggle, verify dark class on html, refresh page, preference preserved

### Implementation for User Story 6

- [ ] T091 [US6] Create `ThemeToggle` component at `frontend/src/components/layout/theme-toggle.tsx` — Shadcn DropdownMenu with Sun/Moon/Monitor icons for Light/Dark/System options, uses `useTheme()` from next-themes
- [ ] T092 [US6] Integrate ThemeToggle into SiteHeader at `frontend/src/components/layout/site-header.tsx` and AppHeader at `frontend/src/components/layout/app-header.tsx`

**Checkpoint**: Theme toggle works on all pages, instant switch, persists across sessions. SC-007 met.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories — responsive, error handling, search, edge cases

- [ ] T093 [P] Create `LoadingSkeleton` components at `frontend/src/components/shared/loading-skeleton.tsx` — reusable skeleton variants for cards, text blocks, tables. Apply to all pages with data fetching.
- [ ] T094 [P] Create error boundary and retry UI at `frontend/src/components/shared/error-boundary.tsx` — catches React errors, shows user-friendly message with "Try Again" button (edge case: backend unavailable)
- [ ] T095 [P] Create search API module at `frontend/src/lib/api/search.ts` — `searchContent(query, courseId?, page?, pageSize?)` function
- [ ] T096 [P] Create search hooks at `frontend/src/hooks/use-search.ts` — `useSearch(query, options)` with debounced input, pagination
- [ ] T097 Create search page at `frontend/src/app/(app)/search/page.tsx` — search input, filters (course, content type), SearchResultList with title, snippet, course name, link to chapter/quiz
- [ ] T098 Mobile responsive audit: test all pages at 320px, 768px, 1024px, 1280px viewports. Fix any overflow, touch target (<44px), or readability issues across all components
- [ ] T099 [P] Handle edge case: single-chapter course — hide prev/next in ChapterNavigation, show completion option directly in `frontend/src/components/course/chapter-navigation.tsx`
- [ ] T100 [P] Handle edge case: quiz partial submission — add warning dialog when submitting with unanswered questions in `frontend/src/app/(app)/quizzes/[quizId]/page.tsx`
- [ ] T101 [P] Handle edge case: session expiry during quiz — save quiz answers to localStorage, restore on re-authentication in `frontend/src/app/(app)/quizzes/[quizId]/page.tsx`
- [ ] T102 [P] Add `<meta>` tags and OpenGraph data for SEO on public pages: landing, catalog, course overview in `frontend/src/app/(marketing)/` pages
- [ ] T103 Run Vitest with coverage: `pnpm vitest --coverage` — verify ≥80% statements, branches, functions, lines. Fix gaps.
- [ ] T104 Run Playwright E2E suite across all viewports: `pnpm playwright test` — all 6 user story E2E tests must pass on mobile, tablet, desktop
- [ ] T105 Run quickstart.md validation — follow setup steps from `specs/010-web-frontend/quickstart.md` on a clean environment, verify all commands work

**Checkpoint**: All edge cases handled, 80%+ coverage, E2E passes on all viewports, search works, responsive verified.

---

## Dependencies & Execution Order

### Phase Dependencies

```
Phase 1: Setup ──────────────────────────────────────────┐
                                                          ▼
Phase 2: Foundational (API client, providers, root) ─────┐
                                                          │
        ┌─────────────────────────────────────────────────┤
        ▼                                                 ▼
Phase 3: US1 (public pages)              Phase 4: US5 (auth) ──────────┐
  No auth needed                           Blocks US2/US3/US4          │
        │                                                               │
        │                          ┌────────────────┬──────────────────┤
        │                          ▼                ▼                   ▼
        │                  Phase 5: US2      Phase 6: US3       Phase 7: US4
        │                  (chapters)        (quizzes)          (dashboard)
        │                          │                │                   │
        │                          ▼                ▼                   ▼
        │                  Phase 8: US6 (theme) ←── can start after Phase 2
        │                          │
        ▼                          ▼
Phase 9: Polish (after all desired stories complete)
```

### User Story Dependencies

| Story | Depends On | Can Parallel With |
|-------|-----------|-------------------|
| **US1** (Browse Courses) | Phase 2 only | US5 |
| **US5** (Auth & Profile) | Phase 2 only | US1 |
| **US2** (Chapter Content) | US5 (auth + app shell) | US3, US4 |
| **US3** (Quizzes) | US5 (auth + app shell) | US2, US4 |
| **US4** (Dashboard) | US5 (auth), US2 (progress API) | US3 |
| **US6** (Theme) | Phase 2 only | Any story |

### Within Each User Story

1. Tests MUST be written and FAIL before implementation (TDD RED)
2. API modules before hooks
3. Hooks before components
4. Components before pages
5. Page integration last (TDD GREEN)
6. Story complete before moving to next priority (unless parallelized)

### Parallel Opportunities

**Phase 1** (all [P] tasks):
- T004, T005, T006, T007, T008, T009 can all run after T001-T003

**Phase 2** (within phase):
- T012, T013, T015, T017, T018, T019 can run in parallel after T010, T011

**Phase 3 & 4** (cross-story):
- US1 and US5 can be developed in parallel (different route groups, no shared components)

**Phase 5, 6, 7** (cross-story):
- US2, US3, US4 can all start after US5 completes (different pages, minimal overlap)
- US2 progress API module (T066) should complete before US4 hooks (T083)

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together (RED phase):
Task: "Write unit test for useCourses hook" (T020)
Task: "Write unit test for CourseCard component" (T021)
Task: "Write unit test for ChapterListItem component" (T022)
Task: "Write E2E test for course discovery flow" (T023)

# Launch all US1 API + components together (GREEN phase):
Task: "Create courses API module" (T024)
Task: "Create chapters API module" (T025)
# Then after API modules:
Task: "Create CourseCard component" (T027)
Task: "Create CourseCatalog component" (T028)
Task: "Create ChapterListItem component" (T029)
Task: "Create SiteHeader component" (T031)
Task: "Create SiteFooter component" (T032)
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (~T001-T009)
2. Complete Phase 2: Foundational (~T010-T019)
3. Complete Phase 3: User Story 1 (~T020-T035)
4. **STOP and VALIDATE**: Landing page + catalog + course overview work independently
5. Deploy/demo: Public-facing course discovery with no auth required

### Incremental Delivery

1. Setup + Foundational → Foundation ready
2. **US1** (Browse Courses) → Test independently → Deploy (MVP!)
3. **US5** (Auth) → Test independently → Deploy (auth gated)
4. **US2** (Chapters) → Test independently → Deploy (core learning)
5. **US3** (Quizzes) → Test independently → Deploy (assessment)
6. **US4** (Dashboard) → Test independently → Deploy (progress)
7. **US6** (Theme) → Test independently → Deploy (QoL)
8. Polish → Final validation → Ship

### Suggested MVP Scope

**MVP = Phase 1 + Phase 2 + Phase 3 (US1 only)**

This delivers: Landing page, course catalog, course overview — the entry point for all users. Zero auth complexity. Can be demoed and deployed immediately.

---

## Summary

| Metric | Count |
|--------|-------|
| **Total tasks** | 105 |
| **Setup tasks** | 9 (T001-T009) |
| **Foundational tasks** | 10 (T010-T019) |
| **US1 tasks** | 16 (T020-T035) |
| **US5 tasks** | 16 (T036-T051) |
| **US2 tasks** | 15 (T052-T066) |
| **US3 tasks** | 11 (T067-T077) |
| **US4 tasks** | 11 (T078-T088) |
| **US6 tasks** | 4 (T089-T092) |
| **Polish tasks** | 13 (T093-T105) |
| **Test tasks** | 30 (TDD: RED before GREEN) |
| **Parallelizable [P] tasks** | 62 |

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps task to specific user story for traceability
- Each user story is independently completable and testable
- Verify tests fail before implementing (TDD RED → GREEN)
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- MSW mocks backend during development; replace with real API as backend becomes available
