---
id: 002
title: Create Navigation Implementation Plan
stage: plan
date: 2026-02-05
surface: agent
model: claude-opus-4-5-20251101
feature: 003-chapter-navigation
branch: 011-admin-dashboard
user: pc1
command: /sp.plan
labels: ["navigation", "plan", "phase-1", "deterministic"]
links:
  spec: specs/003-chapter-navigation/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/003-chapter-navigation/plan.md
  - specs/003-chapter-navigation/research.md
  - specs/003-chapter-navigation/data-model.md
  - specs/003-chapter-navigation/quickstart.md
  - specs/003-chapter-navigation/contracts/openapi.yaml
tests:
  - none (planning phase - tests defined in tasks.md)
---

## Prompt

spec 003-chapter-navigation

at this location in my current project C:\Users\pc1\Desktop\course-companion-FTE\specs\003-chapter-navigation

## Response snapshot

Executed `/sp.plan` workflow for 003-chapter-navigation feature. Created complete implementation plan including:

- **plan.md**: Full implementation plan with constitution check (all gates passed), 5 architecture decisions (navigation query strategy, lock status computation, user position tracking, TOC response design, boundary condition handling), risk analysis, success criteria mapping, and project structure.
- **research.md**: Resolved 5 research questions covering navigation query optimization (direct ORDER BY selected), user position persistence (dedicated table), unauthenticated TOC handling, lock status tiers, and deleted chapter handling.
- **data-model.md**: New UserPosition entity with SQLAlchemy model, navigation response schemas (ChapterMetadata, NextChapterResponse, PreviousChapterResponse, TOCChapter, TableOfContentsResponse, CurrentChapterResponse), migration script, and index recommendations.
- **quickstart.md**: Step-by-step setup guide for implementing the navigation system.
- **contracts/openapi.yaml**: OpenAPI 3.1 contract for all 4 navigation endpoints with request/response schemas, examples, and error codes.

## Outcome

- ✅ Impact: Complete planning phase for chapter navigation — ready for /sp.tasks
- 🧪 Tests: None yet (planning phase — tests will be defined in tasks.md via TDD)
- 📁 Files: 5 artifacts created (plan.md, research.md, data-model.md, quickstart.md, contracts/openapi.yaml)
- 🔁 Next prompts: Run `/sp.tasks` to generate TDD task list for 003-chapter-navigation
- 🧠 Reflection: Clean planning flow. Feature depends on 002-content-management Chapter model. All constitution gates passed. Key decision: direct ORDER BY query for navigation (simplest, meets <100ms requirement).

## Evaluation notes (flywheel)

- Failure modes observed: Agent context update script failed (template not found at expected path) — non-blocking
- Graders run and results (PASS/FAIL): Constitution Check PASS (all 9 principles verified)
- Prompt variant (if applicable): standard /sp.plan workflow
- Next experiment (smallest change to try): Ensure agent-file-template.md exists in .specify/templates/ for future runs
