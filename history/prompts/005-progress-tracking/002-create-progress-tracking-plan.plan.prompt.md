---
id: 002
title: Create Progress Tracking Plan
stage: plan
date: 2026-02-05
surface: agent
model: claude-opus-4-5-20251101
feature: 005-progress-tracking
branch: 005-progress-tracking
user: pc1
command: /sp.plan
labels: ["progress-tracking", "plan", "phase-1", "deterministic"]
links:
  spec: specs/005-progress-tracking/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/005-progress-tracking/plan.md
  - specs/005-progress-tracking/research.md
  - specs/005-progress-tracking/data-model.md
  - specs/005-progress-tracking/contracts/openapi.yaml
  - specs/005-progress-tracking/quickstart.md
tests:
  - None (plan phase - tests defined in upcoming tasks.md)
---

## Prompt

005-progress-tracking at this location C:\Users\pc1\Desktop\course-companion-FTE\specs\005-progress-tracking in my current directory

## Response snapshot

Created complete implementation plan for the Progress Tracking System (Feature 005). Generated 5 artifacts:

1. **plan.md** — Implementation plan with technical context, constitution check (all PASS), 5 architecture decisions (denormalized streaks, inline achievement evaluation, quiz history via existing table, bidirectional status transitions, X-User-ID header), project structure, risk analysis, and success criteria mapping for all 6 user stories.

2. **research.md** — Phase 0 research covering streak calculation algorithm (UTC date comparison), achievement rule engine design (enum-based conditions with 8 predefined achievements), progress aggregation query patterns (DB-level COUNT/FILTER), concurrent update handling (PostgreSQL UPSERT), and quiz history retrieval pattern (JOIN existing quiz_attempts).

3. **data-model.md** — 4 new entities: Progress (user x chapter status), Streak (denormalized per-user), Achievement (catalog with condition types), UserAchievement (join table). Includes SQLAlchemy models, Pydantic schemas, migrations, indexes, and seed data.

4. **contracts/openapi.yaml** — OpenAPI 3.1 spec with 6 endpoints: GET overall progress, GET course progress, PUT chapter progress, GET streak, GET quiz history, GET achievements. Full request/response schemas with examples.

5. **quickstart.md** — Developer guide with file creation list, implementation order (TDD), key code patterns (UPSERT, streak update, DB aggregation), and test commands.

Key architecture decisions:
- Denormalized streak storage (O(1) reads) updated atomically with each activity
- Achievement evaluation inline during progress update (same request per SC-006)
- Quiz history queries existing quiz_attempts table (no duplication)
- PostgreSQL UPSERT for concurrent-safe progress updates
- All operations deterministic — zero LLM calls (Phase 1 compliant)

## Outcome

- Impact: Complete plan artifacts for progress tracking feature ready for /sp.tasks
- Tests: No tests in plan phase; test strategy defined in quickstart.md
- Files: 5 new files created in specs/005-progress-tracking/
- Next prompts: /sp.tasks 005-progress-tracking, then /sp.implement
- Reflection: Plan follows established patterns from features 001-004. Three separate services (progress, streak, achievement) provide clean separation of concerns while keeping each service focused and testable.

## Evaluation notes (flywheel)

- Failure modes observed: setup-plan.ps1 detected branch 011-admin-dashboard instead of 005-progress-tracking; resolved by using user-specified path directly
- Graders run and results (PASS/FAIL): Constitution check PASS (all 9 principles)
- Prompt variant (if applicable): standard /sp.plan with explicit path
- Next experiment (smallest change to try): Run /sp.tasks to generate TDD task list
