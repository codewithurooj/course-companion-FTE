# Quickstart: 010-web-frontend

**Date**: 2026-02-16 | **Feature**: Web Frontend for Course Companion FTE

## Prerequisites

- Node.js 20+ (LTS)
- pnpm (recommended) or npm
- Backend API running locally on `http://localhost:8000`

## Setup

```bash
# 1. Create Next.js project
cd course-companion-FTE
npx create-next-app@14 frontend \
  --typescript \
  --tailwind \
  --eslint \
  --app \
  --src-dir \
  --import-alias "@/*"

# 2. Install dependencies
cd frontend
pnpm add @tanstack/react-query next-themes
pnpm add -D vitest @vitejs/plugin-react jsdom \
  @testing-library/react @testing-library/jest-dom @testing-library/user-event \
  playwright @playwright/test msw

# 3. Initialize Shadcn/ui
npx shadcn@latest init
# Select: New York style, Zinc base color, CSS variables: yes

# 4. Add core Shadcn components
npx shadcn@latest add button card input form select \
  avatar badge separator scroll-area tabs \
  radio-group progress alert accordion \
  breadcrumb sidebar sheet navigation-menu \
  dropdown-menu table calendar chart
```

## Project Structure

```
frontend/
├── src/
│   ├── app/
│   │   ├── (marketing)/          # Public pages
│   │   │   ├── page.tsx          # Landing page
│   │   │   ├── courses/
│   │   │   │   ├── page.tsx      # Course catalog
│   │   │   │   └── [slug]/
│   │   │   │       └── page.tsx  # Course overview
│   │   │   └── layout.tsx        # Marketing layout (header + footer)
│   │   ├── (auth)/               # Auth pages
│   │   │   ├── login/page.tsx
│   │   │   ├── register/page.tsx
│   │   │   └── layout.tsx        # Centered card layout
│   │   ├── (app)/                # Authenticated pages
│   │   │   ├── dashboard/page.tsx
│   │   │   ├── profile/page.tsx
│   │   │   ├── courses/
│   │   │   │   └── [slug]/
│   │   │   │       └── chapters/
│   │   │   │           └── [chapterId]/
│   │   │   │               └── page.tsx  # Chapter viewer
│   │   │   ├── quizzes/
│   │   │   │   └── [quizId]/page.tsx     # Quiz page
│   │   │   └── layout.tsx        # App shell (sidebar + header)
│   │   ├── layout.tsx            # Root layout (providers)
│   │   └── globals.css           # Tailwind + CSS variables
│   ├── components/
│   │   ├── ui/                   # Shadcn/ui components (auto-generated)
│   │   ├── course/               # Course-specific components
│   │   │   ├── course-card.tsx
│   │   │   ├── course-catalog.tsx
│   │   │   └── chapter-nav.tsx
│   │   ├── quiz/                 # Quiz components
│   │   │   ├── quiz-question.tsx
│   │   │   ├── quiz-results.tsx
│   │   │   └── answer-option.tsx
│   │   ├── dashboard/            # Dashboard components
│   │   │   ├── progress-chart.tsx
│   │   │   ├── streak-calendar.tsx
│   │   │   └── recent-activity.tsx
│   │   ├── layout/               # Layout components
│   │   │   ├── app-sidebar.tsx
│   │   │   ├── site-header.tsx
│   │   │   ├── site-footer.tsx
│   │   │   └── theme-toggle.tsx
│   │   └── shared/               # Shared components
│   │       ├── upgrade-prompt.tsx
│   │       └── loading-skeleton.tsx
│   ├── lib/
│   │   ├── api/                  # API client layer
│   │   │   ├── client.ts         # Base fetch wrapper with auth
│   │   │   ├── courses.ts        # Course API functions
│   │   │   ├── chapters.ts       # Chapter API functions
│   │   │   ├── quizzes.ts        # Quiz API functions
│   │   │   ├── progress.ts       # Progress API functions
│   │   │   ├── search.ts         # Search API functions
│   │   │   ├── access.ts         # Access control API functions
│   │   │   ├── auth.ts           # Auth API functions
│   │   │   └── types.ts          # Shared TypeScript interfaces
│   │   ├── utils.ts              # Utility functions (cn, formatDate, etc.)
│   │   └── constants.ts          # App constants
│   ├── hooks/                    # Custom React hooks
│   │   ├── use-courses.ts        # TanStack Query hooks for courses
│   │   ├── use-chapters.ts       # TanStack Query hooks for chapters
│   │   ├── use-quiz.ts           # TanStack Query hooks for quizzes
│   │   ├── use-progress.ts       # TanStack Query hooks for progress
│   │   ├── use-auth.ts           # Auth hooks (login, logout, session)
│   │   └── use-search.ts         # Search hooks
│   ├── providers/
│   │   ├── query-provider.tsx    # TanStack Query provider
│   │   └── theme-provider.tsx    # next-themes provider
│   └── middleware.ts             # Auth middleware (route protection)
├── __tests__/
│   ├── unit/                     # Vitest unit tests
│   ├── integration/              # Vitest integration tests
│   └── e2e/                      # Playwright E2E tests
├── public/                       # Static assets
├── next.config.ts
├── tailwind.config.ts
├── vitest.config.ts
├── playwright.config.ts
├── tsconfig.json
└── package.json
```

## Configuration Files

### `vitest.config.ts`
```typescript
import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';
import path from 'path';

export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    setupFiles: ['./__tests__/setup.ts'],
    include: ['./__tests__/unit/**/*.test.{ts,tsx}', './__tests__/integration/**/*.test.{ts,tsx}'],
    coverage: {
      provider: 'v8',
      thresholds: { statements: 80, branches: 80, functions: 80, lines: 80 },
    },
  },
  resolve: {
    alias: { '@': path.resolve(__dirname, './src') },
  },
});
```

### `playwright.config.ts`
```typescript
import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './__tests__/e2e',
  fullyParallel: true,
  use: { baseURL: 'http://localhost:3000' },
  projects: [
    { name: 'mobile', use: { ...devices['iPhone 13'] } },
    { name: 'tablet', use: { ...devices['iPad Mini'] } },
    { name: 'desktop', use: { ...devices['Desktop Chrome'] } },
  ],
  webServer: {
    command: 'pnpm dev',
    url: 'http://localhost:3000',
    reuseExistingServer: true,
  },
});
```

## Environment Variables

```env
# .env.local
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_APP_NAME=Course Companion
```

## Development Commands

```bash
# Development
pnpm dev                          # Start dev server (port 3000)

# Testing
pnpm vitest                       # Run unit tests
pnpm vitest --coverage            # Run with coverage
pnpm playwright test              # Run E2E tests
pnpm playwright test --ui         # E2E with interactive UI

# Build
pnpm build                        # Production build
pnpm start                        # Start production server

# Linting
pnpm lint                         # ESLint
pnpm type-check                   # TypeScript check (tsc --noEmit)
```

## API Client Pattern

```typescript
// src/lib/api/client.ts
const API_URL = process.env.NEXT_PUBLIC_API_URL;

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const token = getAccessToken(); // from cookie/storage
  const res = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token && { Authorization: `Bearer ${token}` }),
      ...options?.headers,
    },
  });
  if (res.status === 401) { /* redirect to login */ }
  if (res.status === 403) { /* show upgrade prompt */ }
  if (!res.ok) throw new ApiError(res.status, await res.json());
  return transformKeys(await res.json()); // snake_case → camelCase
}
```

## TanStack Query Pattern

```typescript
// src/hooks/use-courses.ts
import { useQuery } from '@tanstack/react-query';
import { getCourses } from '@/lib/api/courses';

export function useCourses(offset = 0, limit = 20) {
  return useQuery({
    queryKey: ['courses', { offset, limit }],
    queryFn: () => getCourses({ offset, limit }),
  });
}
```
