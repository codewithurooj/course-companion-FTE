---
id: 003
title: Generate Quiz Tasks
stage: tasks
date: 2026-02-05
surface: agent
model: claude-opus-4-6
feature: 004-rule-based-quiz
branch: 001-foundational-infrastructure
user: pc1
command: /sp.tasks
labels: ["tasks", "quiz", "tdd", "rule-based-grading"]
links:
  spec: specs/004-rule-based-quiz/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/004-rule-based-quiz/tasks.md
tests:
  - null
---

## Prompt

create tasks for 004-ruled-base-quiz at this location in my current directory C:\Users\pc1\Desktop\course-companion-FTE\specs\004-rule-based-quiz

## Response snapshot

Generated tasks.md with 30 tasks across 6 phases organized by user story:
- Phase 1 (Setup): 5 tasks — schemas, QuizAttempt model, migration
- Phase 2 (Foundational): 6 tasks — grading service TDD (grade_answer, grade_quiz, validate_submission_questions)
- Phase 3 (US1 - P1 MVP): 8 tasks — GET /chapters/{id}/quiz + POST /quizzes/{id}/submit with TDD
- Phase 4 (US2 - P2): 3 tasks — GET /users/{id}/quizzes/{id}/attempts with TDD
- Phase 5 (US3 - P3): 3 tasks — multi-question-type grading verification with TDD
- Phase 6 (Polish): 5 tasks — edge cases, coverage gate, zero-LLM verification

14 tasks marked as parallelizable. All tasks follow strict TDD RED-GREEN-REFACTOR cycle. Zero LLM calls — all grading is deterministic exact-match.

## Outcome

- Impact: tasks.md generated with 30 actionable tasks organized by 3 user stories
- Tests: TDD tests specified for all phases (unit, contract, integration)
- Files: specs/004-rule-based-quiz/tasks.md (created)
- Next prompts: /sp.implement or /sp.auto-implement to begin TDD implementation
- Reflection: Good design artifacts made task generation straightforward; data-model.md and openapi.yaml provided exact schemas and contracts to reference

## Evaluation notes (flywheel)

- Failure modes observed: None — all design docs were complete and consistent
- Graders run and results (PASS/FAIL): N/A (task generation, not code)
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): N/A
