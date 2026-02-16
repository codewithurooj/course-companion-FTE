---
id: 002
title: Next.js 14 Frontend Research Best Practices
stage: general
date: 2026-02-15
surface: agent
model: claude-opus-4-6
feature: 010-web-frontend
branch: main
user: user
command: research
labels: ["next.js", "frontend", "architecture", "research", "shadcn", "react-query", "testing"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
  - history/prompts/010-web-frontend/002-nextjs14-frontend-research.general.prompt.md
tests:
  - none
---

## Prompt

Research the best practices for building a Next.js 14 web frontend with these requirements:
- TypeScript, Tailwind CSS, Shadcn/ui, React Query (TanStack Query)
- Pages: Landing, Course Overview, Chapter Viewer, Quiz, Dashboard, Profile
- Mobile-first responsive design
- Dark/light mode with next-themes
- Authentication (connecting to FastAPI backend)
- Real-time progress updates

I need to know:
1. Recommended Next.js 14 App Router project structure for an LMS-style app
2. Best auth pattern for Next.js + FastAPI (JWT tokens, middleware, etc.)
3. Shadcn/ui component recommendations for these page types
4. React Query patterns for data fetching with Next.js App Router
5. Testing stack: Vitest for unit tests, Playwright for E2E
6. Dark/light mode implementation with next-themes + Tailwind

## Response snapshot

Comprehensive research covering all 6 areas with code examples:
1. Full project structure using route groups (marketing), (auth), (app) with feature-based component folders
2. Custom JWT + Next.js middleware auth pattern recommended over NextAuth for this stack
3. Detailed shadcn/ui component mapping per page (Landing, Course, Chapter, Quiz, Dashboard, Profile)
4. Three React Query patterns: HydrationBoundary prefetch, client-only fetch, optimistic mutations
5. Vitest config with 80% coverage thresholds + Playwright config with mobile viewport testing
6. next-themes + Tailwind darkMode: 'class' with shadcn CSS variables for zero-effort dark mode

## Outcome

- Impact: Research completed, ready to inform Phase 3 frontend spec and implementation
- Tests: N/A (research only)
- Files: PHR created
- Next prompts: Create frontend spec, set up Next.js project, implement auth pattern
- Reflection: Thorough web research with multiple sources confirmed consistent patterns across the ecosystem

## Evaluation notes (flywheel)

- Failure modes observed: None
- Graders run and results (PASS/FAIL): N/A
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): N/A
