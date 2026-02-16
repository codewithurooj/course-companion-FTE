---
id: 002
title: LLM-Graded Assessment Implementation Plan
stage: plan
date: 2026-02-13
surface: agent
model: claude-opus-4-6
feature: 009-llm-graded-assessment
branch: 009-llm-graded-assessment
user: user
command: /sp.plan
labels: ["plan", "phase-2", "hybrid-intelligence", "assessment", "llm-grading"]
links:
  spec: specs/009-llm-graded-assessment/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/009-llm-graded-assessment/plan.md
  - specs/009-llm-graded-assessment/research.md
  - specs/009-llm-graded-assessment/data-model.md
  - specs/009-llm-graded-assessment/contracts/openapi.yaml
  - specs/009-llm-graded-assessment/quickstart.md
tests:
  - null
---

## Prompt

llm-graded-assessment at this location in my current directory C:\Users\user\Desktop\data\projects\course-companion-FTE\specs\009-llm-graded-assessment

## Response snapshot

Created complete implementation plan for 009-llm-graded-assessment feature (Phase 2 hybrid intelligence). Generated 5 artifacts:

1. **plan.md** — Full implementation plan with constitution check (PASSED all 9 principles), 6 design decisions (reuse llm_service, single assessment_logs table, constants-based rate limits, fallback evaluation, question hash privacy, score clamping), API design for POST /premium/assess, 16 test scenarios, cost analysis ($0.013/assessment), and dependency mapping to 008-adaptive-learning-path.

2. **research.md** — 8 research decisions covering LLM provider (Claude Sonnet via anthropic SDK), prompt design (system + user message structure), rate limiting (DB-backed daily counter), fallback strategy (heuristic scoring with clear indicator), cost estimation (~1500 tokens ≈ $0.013), assessment log schema, premium route reuse from 008, and response parsing with Pydantic validation.

3. **data-model.md** — AssessmentLog entity with 12 fields (user_id, question_hash, token counts, estimated_cost, evaluation_method, score, max_points), composite index for rate limiting queries (user_id + created_at), migration SQL, and Pydantic schemas (AssessmentRequest, AssessmentResult, AssessmentLogResponse).

4. **contracts/openapi.yaml** — OpenAPI 3.1 specification for POST /premium/assess with full request/response schemas, examples for LLM-graded and fallback responses, and error responses (403, 422, 429).

5. **quickstart.md** — Implementation guide with file creation order, TDD execution sequence, 15 key test scenarios, and verification commands.

## Outcome

- ✅ Impact: Complete Phase 0 (research) and Phase 1 (design) planning for LLM-Graded Assessment feature
- 🧪 Tests: No tests yet — test scenarios defined in plan for /sp.tasks phase
- 📁 Files: 5 new files created in specs/009-llm-graded-assessment/
- 🔁 Next prompts: /sp.tasks to generate task list, then /sp.implement for TDD execution
- 🧠 Reflection: Feature cleanly extends 008's premium infrastructure pattern. Key risk is 008 dependency — if not implemented, 009 setup must bootstrap premium router and llm_service.

## Evaluation notes (flywheel)

- Failure modes observed: setup-plan.ps1 script picked wrong feature directory (011 instead of 009); worked around by reading spec directly
- Graders run and results (PASS/FAIL): Constitution check PASSED (all 9 principles); Post-design re-check PASSED
- Prompt variant (if applicable): null
- Next experiment (smallest change to try): Run /sp.tasks to generate TDD task list with test-first ordering
