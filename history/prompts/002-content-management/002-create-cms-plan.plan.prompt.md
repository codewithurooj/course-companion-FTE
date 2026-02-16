---
id: 002
title: Create Content Management System Implementation Plan
stage: plan
date: 2026-02-05
surface: agent
model: claude-opus-4-5-20251101
feature: 002-content-management
branch: 011-admin-dashboard
user: pc1
command: /sp.plan
labels: ["content-management", "implementation-plan", "phase-1", "r2-storage", "api-design"]
links:
  spec: specs/002-content-management/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/002-content-management/plan.md
  - specs/002-content-management/research.md
  - specs/002-content-management/data-model.md
  - specs/002-content-management/quickstart.md
  - specs/002-content-management/contracts/openapi.yaml
tests:
  - (none - planning phase)
---

## Prompt

002-content-management spec at this location C:\Users\pc1\Desktop\course-companion-FTE\specs\002-content-management

## Response snapshot

Created comprehensive implementation plan for the Content Management System feature (002-content-management). The plan includes:

**Phase 0 - Research (research.md)**:
- R2 content retrieval patterns with boto3
- Content versioning strategy using PostgreSQL + versioned R2 paths
- Premium content gating architecture
- Large content streaming (>500KB threshold)
- Course list query performance optimization

**Phase 1 - Design**:
- **Data Model (data-model.md)**: Enhanced Course and Chapter entities, new ContentVersion entity for versioning support
- **API Contracts (contracts/openapi.yaml)**: 5 endpoints - GET /courses, GET /courses/{id}, GET /courses/{id}/chapters, GET /chapters/{id}, GET /chapters/{id}?version={n}
- **Quickstart Guide (quickstart.md)**: Setup instructions and API usage examples

**Key Architecture Decisions**:
- AD-001: Content in R2, metadata in PostgreSQL
- AD-002: Explicit versioning with versioned paths
- AD-003: API-layer premium gating before R2 fetch
- AD-004: JSON wrapper response with content metadata

**Constitution Compliance**: All 9 principles checked and passed, especially:
- Zero-Backend-LLM: Content served verbatim, no LLM processing
- TDD: Tests planned for tasks.md phase
- Deterministic Backend: All endpoints return deterministic data

## Outcome

- ✅ Impact: Complete Phase 0 and Phase 1 planning artifacts for content management
- 🧪 Tests: None (planning phase - tests defined in upcoming /sp.tasks)
- 📁 Files: 5 files created (plan.md, research.md, data-model.md, quickstart.md, openapi.yaml)
- 🔁 Next prompts: /sp.tasks to generate TDD task list, then /sp.implement for Red-Green-Refactor cycle
- 🧠 Reflection: Plan builds on 001-foundational-infrastructure patterns; established clear dependency chain

## Evaluation notes (flywheel)

- Failure modes observed: None - planning completed successfully
- Graders run and results (PASS/FAIL): Manual review PASS - all spec requirements addressed
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): Generate tasks with proper test-first ordering
