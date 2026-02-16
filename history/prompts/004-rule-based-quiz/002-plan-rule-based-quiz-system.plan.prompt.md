---
id: 002
title: Plan Rule-Based Quiz System
stage: plan
date: 2026-02-05
surface: agent
model: claude-opus-4-5-20251101
feature: 004-rule-based-quiz
branch: 011-admin-dashboard
user: pc1
command: /sp.plan
labels: ["quiz", "grading", "deterministic", "plan", "phase-1"]
links:
  spec: specs/004-rule-based-quiz/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/004-rule-based-quiz/plan.md
  - specs/004-rule-based-quiz/research.md
  - specs/004-rule-based-quiz/data-model.md
  - specs/004-rule-based-quiz/quickstart.md
  - specs/004-rule-based-quiz/contracts/openapi.yaml
tests:
  - none (planning phase - no tests yet)
---

## Prompt

004-rule-based-quiz at this location C:\Users\pc1\Desktop\course-companion-FTE\specs\004-rule-based-quiz

## Response snapshot

Created the full implementation plan for the Rule-Based Quiz System (feature 004). Generated five planning artifacts:

1. **research.md** — Resolved all technical decisions: discriminated union question schema, pure-function deterministic grading (exact match, case-insensitive fill-in-blank), JSONB quiz_attempts persistence, answers-hidden-on-GET pattern, comprehensive edge case handling.

2. **data-model.md** — Defined QuizAttempt entity (new table with user_id, quiz_id, submitted_answers JSONB, score, passed). Enhanced Quiz entity with attempt relationship. Full Pydantic API schemas for QuizResponse (no answers), QuizSubmission, QuizResult (with feedback), and AttemptHistoryResponse.

3. **contracts/openapi.yaml** — OpenAPI 3.1 specification with three endpoints: GET /chapters/{chapter_id}/quiz, POST /quizzes/{quiz_id}/submit, GET /users/{user_id}/quizzes/{quiz_id}/attempts. Full request/response schemas with examples and error responses.

4. **quickstart.md** — Step-by-step implementation guide with file locations, code examples for migration, model, schemas, service, and API routes. Includes test examples and verification checklist.

5. **plan.md** — Master plan with constitution check (all gates passed), architecture decisions (pure function grading, JSONB answers, hidden answers pattern, unlimited retakes), risk analysis, success criteria mapping, and user story implementation mapping.

All artifacts comply with Phase 1 Zero-Backend-LLM constraint — zero LLM inference in grading logic.

## Outcome

- ✅ Impact: Complete planning phase for quiz system with all design artifacts
- 🧪 Tests: None yet (planning phase); test examples provided in quickstart.md
- 📁 Files: 5 artifacts created in specs/004-rule-based-quiz/
- 🔁 Next prompts: /sp.tasks to generate TDD task list, then /sp.implement
- 🧠 Reflection: Leveraged existing data models from 001 and 002 features. Quiz entity already defined in foundational infrastructure, only QuizAttempt is truly new. Grading service designed as pure function for maximum testability.

## Evaluation notes (flywheel)

- Failure modes observed: Agent context update script failed due to missing template (non-blocking)
- Graders run and results (PASS/FAIL): Constitution check PASS (all 9 principles)
- Prompt variant (if applicable): standard /sp.plan workflow
- Next experiment (smallest change to try): Ensure agent context template exists before running update script
