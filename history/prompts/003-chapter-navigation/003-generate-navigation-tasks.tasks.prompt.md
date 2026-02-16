---
id: 003
title: Generate Navigation Tasks
stage: tasks
date: 2026-02-05
surface: agent
model: claude-opus-4-6
feature: 003-chapter-navigation
branch: 003-chapter-navigation
user: pc1
command: /sp.tasks
labels: ["tasks", "navigation", "tdd", "chapter-navigation"]
links:
  spec: specs/003-chapter-navigation/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/003-chapter-navigation/tasks.md
tests:
  - null
---

## Prompt

create tasks for 003-chapter-navigation at this location C:\Users\pc1\Desktop\course-companion-FTE\specs\003-chapter-navigation

## Response snapshot

Generated `tasks.md` with 42 tasks organized across 7 phases:
- Phase 1: Setup (4 tasks) — schemas, UserPosition model, migration
- Phase 2: Foundational (4 tasks) — service skeleton, router, registration
- Phase 3: US1 Next Chapter (7 tasks) — TDD tests + implementation for GET /chapters/{id}/next
- Phase 4: US2 Previous Chapter (7 tasks) — TDD tests + implementation for GET /chapters/{id}/previous
- Phase 5: US3 Table of Contents (7 tasks) — TDD tests + implementation for GET /courses/{id}/toc
- Phase 6: US4 Resume Position (7 tasks) — TDD tests + implementation for GET /users/{id}/current-chapter
- Phase 7: Polish (6 tasks) — edge cases, coverage validation, contract validation

All tasks follow strict TDD Red-Green-Refactor cycle with tests before implementation.

## Outcome

- ✅ Impact: Task list generated covering all 4 user stories from spec.md with full TDD coverage
- 🧪 Tests: 12 test tasks (3 per user story: contract + unit + integration) plus 4 polish test tasks
- 📁 Files: 1 file created (specs/003-chapter-navigation/tasks.md)
- 🔁 Next prompts: /sp.implement to begin TDD implementation starting with Phase 1 Setup
- 🧠 Reflection: Good alignment between spec user stories and task phases. Each story independently testable.

## Evaluation notes (flywheel)

- Failure modes observed: None
- Graders run and results (PASS/FAIL): Format validation PASS — all tasks follow checkbox + ID + labels format
- Prompt variant (if applicable): Standard /sp.tasks workflow
- Next experiment (smallest change to try): None needed — template followed correctly
