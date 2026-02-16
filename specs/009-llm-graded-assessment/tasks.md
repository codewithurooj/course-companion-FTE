# Tasks: LLM-Graded Assessment

**Input**: Design documents from `/specs/009-llm-graded-assessment/`
**Prerequisites**: plan.md ✅, spec.md ✅, research.md ✅, data-model.md ✅, contracts/openapi.yaml ✅, quickstart.md ✅

**Tests**: Required — CLAUDE.md mandates TDD (NON-NEGOTIABLE). All LLM calls mocked in tests.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Verify 008 dependencies exist, create project structure for 009 feature

- [x] T001 Verify 008-adaptive-learning-path dependencies exist: `backend/src/api/premium/router.py`, `backend/src/api/premium/__init__.py`, `backend/src/services/llm_service.py`, `anthropic` in `backend/requirements.txt`, `ANTHROPIC_API_KEY` in `.env.example`
- [x] T002 Create empty module files for 009 feature: `backend/src/models/assessment_log.py`, `backend/src/schemas/assessment.py`, `backend/src/services/assessment_service.py`, `backend/src/api/premium/assess.py`
- [x] T003 [P] Create empty test files: `backend/tests/contract/test_assessment_contracts.py`, `backend/tests/integration/test_assessment_api.py`, `backend/tests/unit/test_assessment_service.py`
- [x] T004 [P] Add `pytest-asyncio` and `unittest.mock` to test dependencies in `backend/requirements-dev.txt` (if not already present from 008)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Pydantic schemas, SQLAlchemy model, migration, and test fixtures that ALL user stories depend on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T005 Create Pydantic request/response schemas (`AssessmentRequest`, `AssessmentResult`, `AssessmentLogResponse`) in `backend/src/schemas/assessment.py` per data-model.md and contracts/openapi.yaml — include all field validations (question 1-2000 chars, student_answer 1-4000 chars, rubric 1-2000 chars, max_points 1-100, evaluation_method pattern `^(llm|rule-based-fallback)$`)
- [x] T006 [P] Create `AssessmentLog` SQLAlchemy model in `backend/src/models/assessment_log.py` per data-model.md — fields: id (UUID PK), user_id (FK users.id), question_hash (String 64), input_tokens, output_tokens, total_tokens, estimated_cost (Numeric 10,6), model_used, evaluation_method, score (nullable), max_points, created_at, updated_at; composite index on (user_id, created_at)
- [x] T007 [P] Create Alembic migration `backend/alembic/versions/009_create_assessment_logs.py` — CREATE TABLE assessment_logs with all columns, indexes `ix_assessment_logs_user_id` and `ix_assessment_logs_user_date`; rollback = DROP TABLE
- [x] T008 Export `AssessmentLog` in `backend/src/models/__init__.py` (if model registry pattern used)
- [x] T009 Add shared assessment test fixtures to `backend/tests/conftest.py` — fixtures for: `sample_assessment_request` (valid AssessmentRequest dict), `mock_llm_response` (valid LLM JSON with score/feedback/strengths/areas_to_improve/model_answer), `pro_user` (Pro-tier authenticated user), `team_user` (Team-tier), `free_user` (Free-tier), `premium_user` (Premium-tier), `mock_llm_service` (patched llm_service.generate returning mock response)

**Checkpoint**: Foundation ready — schemas validate, model maps to DB, fixtures available for all test types

---

## Phase 3: User Story 2 — Premium Access Gating (Priority: P1)

**Goal**: Only Pro-tier and Team-tier users can access `POST /premium/assess`. Free and Premium tier users receive 403 with upgrade prompt.

**Independent Test**: Attempt `POST /premium/assess` with Free, Premium, Pro, and Team tier users — verify 403 for Free/Premium and processing for Pro/Team.

**Why US2 before US1**: Access gating is the entry gate — the endpoint must reject unauthorized tiers before any grading logic runs. This is the thinnest vertical slice.

### Tests for User Story 2 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [x] T010 [P] [US2] Contract test: verify 403 `ErrorResponse` schema matches openapi.yaml (code: `INSUFFICIENT_TIER`, message: string, details with required_tier/current_tier/upgrade_url) in `backend/tests/contract/test_assessment_contracts.py`
- [x] T011 [P] [US2] Integration test: Free-tier user POST `/premium/assess` returns 403 with `INSUFFICIENT_TIER` and upgrade instructions in `backend/tests/integration/test_assessment_api.py`
- [x] T012 [P] [US2] Integration test: Premium-tier user POST `/premium/assess` returns 403 with `INSUFFICIENT_TIER` in `backend/tests/integration/test_assessment_api.py`
- [x] T013 [P] [US2] Integration test: Pro-tier user POST `/premium/assess` with valid body proceeds to processing (returns 200) in `backend/tests/integration/test_assessment_api.py`
- [x] T014 [P] [US2] Integration test: Team-tier user POST `/premium/assess` with valid body proceeds to processing (returns 200) in `backend/tests/integration/test_assessment_api.py`

### Implementation for User Story 2

- [x] T015 [US2] Implement tier-checking logic in `backend/src/services/assessment_service.py` — function `check_assessment_access(user)` that raises `HTTPException(403)` with `INSUFFICIENT_TIER` error body if user tier is not Pro or Team; include `required_tier`, `current_tier`, and `upgrade_url` in details
- [x] T016 [US2] Create `POST /premium/assess` endpoint stub in `backend/src/api/premium/assess.py` — accepts `AssessmentRequest` body, calls `check_assessment_access(user)`, returns placeholder 200 response (minimal AssessmentResult with hardcoded values); wire up auth dependency to resolve current user
- [x] T017 [US2] Register assess router in `backend/src/api/premium/router.py` — add `router.include_router(assess_router)` to mount the `/premium/assess` endpoint
- [x] T018 [US2] Run US2 tests and verify all pass: `pytest backend/tests/ -k "US2 or tier or gating or INSUFFICIENT_TIER" -v`

**Checkpoint**: `POST /premium/assess` rejects Free/Premium users with 403, allows Pro/Team users through. Endpoint exists but returns placeholder grading.

---

## Phase 4: User Story 1 — Submit Free-Form Answer for LLM Grading (Priority: P1) 🎯 MVP

**Goal**: Pro/Team user submits free-form answer with question, rubric, and max_points; receives LLM-evaluated response with score, feedback, strengths, areas_to_improve, model_answer within 30 seconds.

**Independent Test**: Pro user submits valid assessment → receives 200 with all required fields, evaluation_method = "llm", score within [0, max_points].

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [x] T019 [P] [US1] Contract test: verify `AssessmentRequest` schema validates all field constraints (question 1-2000, student_answer 1-4000, rubric 1-2000, max_points 1-100) and rejects invalid inputs in `backend/tests/contract/test_assessment_contracts.py`
- [x] T020 [P] [US1] Contract test: verify `AssessmentResult` schema requires all 7 fields (score, feedback, strengths, areas_to_improve, model_answer, remaining_assessments, evaluation_method) and validates types in `backend/tests/contract/test_assessment_contracts.py`
- [x] T021 [P] [US1] Integration test: Pro user submits valid assessment → 200 with score in [0, max_points], feedback string, strengths array, areas_to_improve array, model_answer string, evaluation_method = "llm" in `backend/tests/integration/test_assessment_api.py`
- [x] T022 [P] [US1] Integration test: submit with missing question field → 422 VALIDATION_ERROR in `backend/tests/integration/test_assessment_api.py`
- [x] T023 [P] [US1] Integration test: submit with empty/whitespace-only student_answer → 422 with "Answer cannot be empty" in `backend/tests/integration/test_assessment_api.py`
- [x] T024 [P] [US1] Integration test: submit with student_answer > 4000 chars → 422 with character limit message in `backend/tests/integration/test_assessment_api.py`
- [x] T025 [P] [US1] Integration test: submit with max_points = 0 → 422; max_points = 101 → 422 in `backend/tests/integration/test_assessment_api.py`
- [x] T026 [P] [US1] Unit test: `build_assessment_prompt()` constructs correct system prompt and user message with question, rubric, max_points, student_answer in `backend/tests/unit/test_assessment_service.py`
- [x] T027 [P] [US1] Unit test: `parse_llm_response()` parses valid JSON into AssessmentResult; clamps score to [0, max_points] if LLM returns out-of-range value in `backend/tests/unit/test_assessment_service.py`
- [x] T028 [P] [US1] Unit test: `compute_question_hash()` returns 64-char hex SHA-256 of question text in `backend/tests/unit/test_assessment_service.py`

### Implementation for User Story 1

- [x] T029 [US1] Implement `build_assessment_prompt(question, rubric, max_points, student_answer)` in `backend/src/services/assessment_service.py` — returns system prompt (grader role + JSON schema instruction) and user message per research.md R2 prompt structure
- [x] T030 [US1] Implement `parse_llm_response(raw_json, max_points)` in `backend/src/services/assessment_service.py` — parse JSON string into dict, validate with AssessmentResult schema, clamp score to [0, max_points], raise ValueError on unparseable input
- [x] T031 [US1] Implement `compute_question_hash(question)` in `backend/src/services/assessment_service.py` — returns SHA-256 hex digest of question text
- [x] T032 [US1] Implement `grade_assessment(user, request: AssessmentRequest)` orchestrator in `backend/src/services/assessment_service.py` — calls check_assessment_access → build_assessment_prompt → llm_service.generate (30s timeout) → parse_llm_response → returns AssessmentResult with evaluation_method="llm"
- [x] T033 [US1] Update `POST /premium/assess` endpoint in `backend/src/api/premium/assess.py` — replace placeholder with call to `grade_assessment()`, return full AssessmentResult; handle 422 validation errors from Pydantic with structured error response matching openapi.yaml
- [x] T034 [US1] Run US1 tests and verify all pass: `pytest backend/tests/ -k "US1 or assessment_request or assessment_result or grade" -v`

**Checkpoint**: Pro/Team user can submit free-form answer and receive LLM-graded evaluation. Validation rejects bad input with 422. This is the **MVP** — core value proposition works.

---

## Phase 5: User Story 3 — Rate Limiting (Priority: P2)

**Goal**: Pro users limited to 10 assessments/day, Team users to 20/day. Users see remaining count and get 429 when limit reached.

**Independent Test**: Submit 11 assessments as Pro user in one day — first 10 succeed with decreasing `remaining_assessments`, 11th returns 429 with reset time.

### Tests for User Story 3 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [x] T035 [P] [US3] Contract test: verify 429 `ErrorResponse` schema matches openapi.yaml (code: `RATE_LIMIT_EXCEEDED`, details with daily_limit/used_today/resets_at ISO timestamp) in `backend/tests/contract/test_assessment_contracts.py`
- [x] T036 [P] [US3] Integration test: Pro user at 9 assessments today submits #10 → 200 with remaining_assessments: 0 in `backend/tests/integration/test_assessment_api.py`
- [x] T037 [P] [US3] Integration test: Pro user at 10 assessments today submits #11 → 429 RATE_LIMIT_EXCEEDED with daily_limit: 10, used_today: 10, resets_at in `backend/tests/integration/test_assessment_api.py`
- [x] T038 [P] [US3] Integration test: Team user at 19 assessments submits #20 → 200 with remaining_assessments: 0 in `backend/tests/integration/test_assessment_api.py`
- [x] T039 [P] [US3] Integration test: Team user at 20 assessments submits #21 → 429 with daily_limit: 20 in `backend/tests/integration/test_assessment_api.py`
- [x] T040 [P] [US3] Unit test: `get_daily_usage_count(user_id)` returns correct count from assessment_logs for current UTC day in `backend/tests/unit/test_assessment_service.py`
- [x] T041 [P] [US3] Unit test: `check_rate_limit(user)` returns remaining count for under-limit user; raises 429 for at-limit user with correct reset time (next midnight UTC) in `backend/tests/unit/test_assessment_service.py`
- [x] T042 [P] [US3] Unit test: `get_tier_daily_limit(tier)` returns 10 for Pro, 20 for Team in `backend/tests/unit/test_assessment_service.py`

### Implementation for User Story 3

- [x] T043 [US3] Define rate limit constants in `backend/src/services/assessment_service.py` — `DAILY_LIMIT_PRO = 10`, `DAILY_LIMIT_TEAM = 20`; implement `get_tier_daily_limit(tier)` helper
- [x] T044 [US3] Implement `get_daily_usage_count(db, user_id)` in `backend/src/services/assessment_service.py` — query `COUNT(*) FROM assessment_logs WHERE user_id = :user_id AND created_at >= today_utc_start AND created_at < tomorrow_utc_start`
- [x] T045 [US3] Implement `check_rate_limit(db, user)` in `backend/src/services/assessment_service.py` — get daily usage, compare against tier limit, raise `HTTPException(429)` with `RATE_LIMIT_EXCEEDED` body including daily_limit, used_today, resets_at (next midnight UTC ISO string) if limit reached; return remaining count if under limit
- [x] T046 [US3] Integrate rate limiting into `grade_assessment()` orchestrator in `backend/src/services/assessment_service.py` — call `check_rate_limit` after tier check and before LLM call; pass remaining_assessments into AssessmentResult
- [x] T047 [US3] Run US3 tests and verify all pass: `pytest backend/tests/ -k "US3 or rate_limit or daily_limit or remaining" -v`

**Checkpoint**: Pro users capped at 10/day, Team at 20/day. Response includes remaining_assessments. 429 returned with clear reset info when limit hit.

---

## Phase 6: User Story 4 — Graceful Fallback (Priority: P2)

**Goal**: When LLM fails (timeout >30s, error, malformed response), return simplified rule-based evaluation with clear `evaluation_method: "rule-based-fallback"` indicator.

**Independent Test**: Simulate LLM timeout/error → verify 200 returned with fallback evaluation, evaluation_method = "rule-based-fallback", no cost logged.

### Tests for User Story 4 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [x] T048 [P] [US4] Integration test: LLM service times out (>30s) → 200 with evaluation_method: "rule-based-fallback" and fallback feedback message in `backend/tests/integration/test_assessment_api.py`
- [x] T049 [P] [US4] Integration test: LLM service raises exception → 200 with evaluation_method: "rule-based-fallback" in `backend/tests/integration/test_assessment_api.py`
- [x] T050 [P] [US4] Unit test: `generate_fallback_evaluation(student_answer, max_points)` returns AssessmentResult with heuristic score based on answer length, fallback feedback text, evaluation_method = "rule-based-fallback" in `backend/tests/unit/test_assessment_service.py`
- [x] T051 [P] [US4] Unit test: `parse_llm_response()` with malformed/unparseable JSON triggers fallback path in `backend/tests/unit/test_assessment_service.py`

### Implementation for User Story 4

- [x] T052 [US4] Implement `generate_fallback_evaluation(student_answer, max_points)` in `backend/src/services/assessment_service.py` — heuristic score proportional to answer length, feedback = "This assessment was evaluated using a simplified method due to temporary LLM unavailability. For a detailed evaluation, please resubmit.", strengths = ["Answer was submitted"], areas_to_improve = ["Resubmit for detailed LLM feedback"], model_answer = "Please resubmit for a model answer.", evaluation_method = "rule-based-fallback"
- [x] T053 [US4] Add try/except with timeout handling in `grade_assessment()` orchestrator in `backend/src/services/assessment_service.py` — catch `asyncio.TimeoutError` and `anthropic` SDK exceptions; on failure call `generate_fallback_evaluation()` and set evaluation_method to "rule-based-fallback"
- [x] T054 [US4] Add fallback handling for malformed LLM JSON in `parse_llm_response()` in `backend/src/services/assessment_service.py` — catch `json.JSONDecodeError` and Pydantic `ValidationError`; log error; raise ValueError to trigger fallback path in orchestrator
- [x] T055 [US4] Run US4 tests and verify all pass: `pytest backend/tests/ -k "US4 or fallback or timeout or rule_based" -v`

**Checkpoint**: LLM failures handled gracefully — users always receive a response. Fallback clearly labeled.

---

## Phase 7: User Story 5 — Cost Tracking and Logging (Priority: P3)

**Goal**: Every LLM assessment logged with user_id, timestamp, question_hash, token counts, estimated_cost, model_used, evaluation_method for monitoring and billing reconciliation.

**Independent Test**: Submit assessment → verify assessment_log row created with all required fields; submit fallback assessment → verify estimated_cost = 0.

### Tests for User Story 5 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [x] T056 [P] [US5] Unit test: `log_assessment(db, user_id, question, tokens, cost, method, score, max_points)` creates AssessmentLog row with correct field values in `backend/tests/unit/test_assessment_service.py`
- [x] T057 [P] [US5] Unit test: LLM assessment logs with actual token counts from API response and estimated_cost calculated as `(input_tokens * 3 + output_tokens * 15) / 1_000_000` in `backend/tests/unit/test_assessment_service.py`
- [x] T058 [P] [US5] Unit test: Fallback assessment logs with input_tokens=0, output_tokens=0, total_tokens=0, estimated_cost=0, evaluation_method="rule-based-fallback" in `backend/tests/unit/test_assessment_service.py`
- [x] T059 [P] [US5] Integration test: successful LLM assessment creates assessment_log entry with non-zero token counts and estimated_cost in `backend/tests/integration/test_assessment_api.py`
- [x] T060 [P] [US5] Integration test: fallback assessment creates assessment_log entry with estimated_cost = 0 in `backend/tests/integration/test_assessment_api.py`

### Implementation for User Story 5

- [x] T061 [US5] Implement `calculate_estimated_cost(input_tokens, output_tokens)` in `backend/src/services/assessment_service.py` — cost formula: `(input_tokens * 3 + output_tokens * 15) / 1_000_000` (Claude Sonnet rates: $3/1M input, $15/1M output)
- [x] T062 [US5] Implement `log_assessment(db, user_id, question, input_tokens, output_tokens, estimated_cost, model_used, evaluation_method, score, max_points)` in `backend/src/services/assessment_service.py` — create AssessmentLog row with question_hash via `compute_question_hash()`, total_tokens = input + output, commit to DB
- [x] T063 [US5] Integrate logging into `grade_assessment()` orchestrator in `backend/src/services/assessment_service.py` — after LLM response (or fallback), extract token counts from Anthropic API usage response, calculate cost, call `log_assessment()`; for fallback, log with zero tokens/cost
- [x] T064 [US5] Run US5 tests and verify all pass: `pytest backend/tests/ -k "US5 or log_assessment or cost or token" -v`

**Checkpoint**: All assessments (LLM and fallback) are logged with complete cost tracking data. Admins can query assessment_logs for billing reconciliation.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Isolation verification, coverage, edge cases, and cleanup

- [x] T065 [P] Integration test: verify `POST /quizzes/{id}/submit` (Phase 1 rule-based grading) still works correctly — no changes from 009 feature (FR-011 isolation check) in `backend/tests/integration/test_assessment_api.py`
- [x] T066 [P] Edge case tests: concurrent submissions by same user all count against daily limit in `backend/tests/unit/test_assessment_service.py`
- [x] T067 [P] Edge case tests: malformed rubric (empty string) → 422; question at exactly 2000 chars → accepted; student_answer at exactly 4000 chars → accepted in `backend/tests/contract/test_assessment_contracts.py`
- [x] T068 Run full test suite with coverage: `pytest backend/tests/ -k "assessment" --cov=backend/src --cov-report=term-missing -v` — verify ≥ 80% coverage for all new files
- [x] T069 Review all new files for security: no hardcoded API keys, no PII in logs (only question_hash), proper input validation, no SQL injection vectors
- [x] T070 Run quickstart.md validation — follow quickstart.md steps to verify end-to-end implementation matches documented workflow

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **US2 Access Gating (Phase 3)**: Depends on Foundational — BLOCKS US1 (endpoint must exist with tier check)
- **US1 Core Grading (Phase 4)**: Depends on US2 (needs working endpoint with gating)
- **US3 Rate Limiting (Phase 5)**: Depends on US1 (needs working assessment_logs writes) — can start after Phase 4
- **US4 Graceful Fallback (Phase 6)**: Depends on US1 (needs working LLM call to add fallback around) — can start after Phase 4
- **US5 Cost Tracking (Phase 7)**: Depends on US1 (needs working assessment flow) — can start after Phase 4
- **Polish (Phase 8)**: Depends on all user stories complete

### User Story Dependencies

```
Phase 1 (Setup)
    ↓
Phase 2 (Foundational)
    ↓
Phase 3 (US2: Access Gating) ← P1, must be first (endpoint entry gate)
    ↓
Phase 4 (US1: Core Grading)  ← P1 MVP 🎯
    ↓
    ├── Phase 5 (US3: Rate Limiting)    ← P2, can run in parallel with US4/US5
    ├── Phase 6 (US4: Graceful Fallback) ← P2, can run in parallel with US3/US5
    └── Phase 7 (US5: Cost Tracking)     ← P3, can run in parallel with US3/US4
         ↓
Phase 8 (Polish)
```

### Within Each User Story

1. Tests MUST be written and FAIL before implementation
2. Models → Services → Endpoints (dependency order)
3. Core implementation before integration
4. Story complete before moving to next priority

### Parallel Opportunities

- **Phase 2**: T006 (model) and T007 (migration) can run in parallel; T005 (schemas) can run in parallel with T009 (fixtures)
- **Phase 3**: All US2 tests (T010-T014) can run in parallel
- **Phase 4**: All US1 tests (T019-T028) can run in parallel; T029-T031 (prompt, parse, hash) can run in parallel
- **After Phase 4**: US3, US4, and US5 can ALL start in parallel (different concerns, different functions)
- **Phase 8**: T065, T066, T067 can all run in parallel

---

## Parallel Example: After Phase 4 (MVP Complete)

```bash
# Developer A: User Story 3 (Rate Limiting)
Task: "Unit test get_daily_usage_count" in tests/unit/test_assessment_service.py
Task: "Implement rate limit constants and check_rate_limit" in services/assessment_service.py

# Developer B: User Story 4 (Graceful Fallback)
Task: "Unit test generate_fallback_evaluation" in tests/unit/test_assessment_service.py
Task: "Implement fallback + try/except in grade_assessment" in services/assessment_service.py

# Developer C: User Story 5 (Cost Tracking)
Task: "Unit test log_assessment" in tests/unit/test_assessment_service.py
Task: "Implement calculate_estimated_cost + log_assessment" in services/assessment_service.py
```

---

## Implementation Strategy

### MVP First (US2 + US1 = Core Assessment with Gating)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (schemas, model, migration, fixtures)
3. Complete Phase 3: US2 — Access Gating (endpoint exists, rejects wrong tiers)
4. Complete Phase 4: US1 — Core LLM Grading (Pro/Team can submit and get graded)
5. **STOP and VALIDATE**: Test full flow — Pro user submits → gets LLM evaluation
6. Deploy/demo if ready — this is the **MVP**

### Incremental Delivery

1. Setup + Foundational → Infrastructure ready
2. Add US2 (Access Gating) → Endpoint live, tier-protected → Validate
3. Add US1 (Core Grading) → **MVP!** Pro users can use LLM assessment → Deploy/Demo
4. Add US3 (Rate Limiting) → Cost protection active → Validate
5. Add US4 (Graceful Fallback) → Resilience added → Validate
6. Add US5 (Cost Tracking) → Full observability → Validate
7. Polish → Coverage ≥ 80%, isolation verified, edge cases covered → Ship

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational + US2 together
2. Team completes US1 together (MVP milestone)
3. Once MVP is done:
   - Developer A: US3 (Rate Limiting)
   - Developer B: US4 (Graceful Fallback)
   - Developer C: US5 (Cost Tracking)
4. All reconvene for Polish phase

---

## Summary

| Metric | Count |
|--------|-------|
| **Total Tasks** | 70 |
| **Phase 1 (Setup)** | 4 |
| **Phase 2 (Foundational)** | 5 |
| **Phase 3 (US2 Access Gating)** | 9 |
| **Phase 4 (US1 Core Grading)** | 16 |
| **Phase 5 (US3 Rate Limiting)** | 13 |
| **Phase 6 (US4 Graceful Fallback)** | 8 |
| **Phase 7 (US5 Cost Tracking)** | 9 |
| **Phase 8 (Polish)** | 6 |
| **Test Tasks** | 33 |
| **Implementation Tasks** | 30 |
| **Parallelizable Tasks** | 39 |

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- All LLM calls are mocked in tests — zero real API calls
- Each user story is independently completable and testable
- Verify tests fail before implementing (Red-Green-Refactor)
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
