---
id: 002
title: Search Access Implementation Plan
stage: plan
date: 2026-02-08
surface: agent
model: claude-opus-4-6
feature: 006-search-access
branch: 006-search-access
user: pc1
command: /sp.plan
labels: ["search", "access-control", "postgresql-fts", "planning"]
links:
  spec: specs/006-search-access/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/006-search-access/plan.md
  - specs/006-search-access/research.md
  - specs/006-search-access/data-model.md
  - specs/006-search-access/quickstart.md
  - specs/006-search-access/contracts/search-api.yaml
  - specs/006-search-access/contracts/access-api.yaml
tests:
  - none (planning phase, no tests written yet)
---

## Prompt

/sp.plan 006-search-access spec in my current directory at this location C:\Users\pc1\Desktop\course-companion-FTE\specs\006-search-access

## Response snapshot

Generated full implementation plan for the Search and Access Control System (006-search-access). The plan covers:

1. **Research (Phase 0)**: Evaluated PostgreSQL FTS vs alternatives, chose tsvector + GIN index with `websearch_to_tsquery()` for safe natural language query parsing. Decided on `searchable_content` TEXT column to denormalize R2 content into DB for indexing. Access control uses Python constant `TIER_CONFIG` for upgrade prompts.

2. **Data Model (Phase 1)**: Two new columns on `chapters` table (`searchable_content` TEXT, `search_vector` tsvector), GIN index, DB trigger for auto-updating search vectors. Four new Pydantic schemas: SearchResult, SearchResponse, AccessDecision, UpgradePrompt.

3. **API Contracts (Phase 1)**: OpenAPI 3.1 contracts for `GET /search` (query, filters, pagination) and `GET /access/check` (user_id, chapter_id → AccessDecision with UpgradePrompt).

4. **Implementation Sequence**: 12-step TDD plan — migration → schemas → service tests → service implementation → API contract tests → endpoint implementation → integration tests → router registration → coverage check.

5. **Constitution Check**: All 9 principles pass. Zero LLM calls, deterministic logic, TDD enforced.

## Outcome

- ✅ Impact: Complete implementation plan with 6 artifacts ready for /sp.tasks
- 🧪 Tests: None yet (planning phase — tests defined in task sequence)
- 📁 Files: 6 files created (plan.md, research.md, data-model.md, quickstart.md, 2 contracts)
- 🔁 Next prompts: /sp.tasks to generate task list, then /sp.implement for TDD execution
- 🧠 Reflection: Key insight — chapter content lives in R2 not DB, so a denormalized searchable_content column is needed. Existing AccessService provides good foundation but needs extension for structured AccessDecision responses.

## Evaluation notes (flywheel)

- Failure modes observed: Agent context update script failed (missing template) — non-critical
- Graders run and results (PASS/FAIL): Constitution check PASS (all 9 principles)
- Prompt variant (if applicable): Standard /sp.plan with explicit spec path
- Next experiment (smallest change to try): Run /sp.tasks to generate implementation tasks with TDD ordering
