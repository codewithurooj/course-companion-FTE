# Tasks: Adaptive Learning Path

**Input**: Design documents from `/specs/008-adaptive-learning-path/`
**Prerequisites**: plan.md ✅, spec.md ✅, research.md ✅, data-model.md ✅, contracts/openapi.yaml ✅, quickstart.md ✅

**Tests**: Included — TDD is NON-NEGOTIABLE per project constitution (CLAUDE.md). Tests are written FIRST, verified to FAIL, then implementation follows.

**Organization**: Tasks grouped by user story to enable independent implementation and testing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2)
- Exact file paths included in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create premium feature directory structure, install dependencies, configure settings

- [x] T001 Create premium API package structure: `backend/src/api/premium/__init__.py`, `backend/src/api/premium/router.py`
- [x] T002 Add `anthropic>=0.40.0` to `backend/requirements.txt` and install dependencies
- [x] T003 Add Anthropic and cost ceiling environment variables to `backend/.env.example` (ANTHROPIC_API_KEY, ANTHROPIC_MODEL, LLM_INPUT_TOKEN_COST, LLM_OUTPUT_TOKEN_COST, DEFAULT_PRO_MONTHLY_LIMIT, DEFAULT_TEAM_MONTHLY_LIMIT)
- [x] T004 Add Anthropic/LLM settings to application config in `backend/src/config.py` (anthropic_api_key, anthropic_model, llm_input_token_cost, llm_output_token_cost)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core models, schemas, and services that ALL user stories depend on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Models

- [x] T005 [P] Create `UsageRecord` SQLAlchemy model in `backend/src/models/usage_record.py` — fields: id (UUID PK), user_id (FK→users.id, indexed), feature (String50), input_tokens (Integer≥0), output_tokens (Integer≥0), cost_usd (Numeric10,6≥0), model_id (String100), request_metadata (JSONB nullable), created_at, updated_at. Add composite index on (user_id, created_at)
- [x] T006 [P] Create `CostCeiling` SQLAlchemy model in `backend/src/models/cost_ceiling.py` — fields: id (UUID PK), tier (Enum SubscriptionTier, UNIQUE), monthly_limit_usd (Numeric10,2 >0), warning_threshold_pct (Integer, default=80, range 1-99), created_at, updated_at
- [x] T007 [P] Add `subscription_expires_at` (DateTime(tz), nullable) column to existing User model in `backend/src/models/user.py`
- [x] T008 Generate and run Alembic migrations for UsageRecord, CostCeiling tables and User.subscription_expires_at column
- [x] T009 Create seed data script/migration for CostCeiling defaults: Pro=$5.00/80%, Team=$20.00/80%

### Schemas

- [x] T010 [P] Create premium Pydantic schemas in `backend/src/schemas/premium.py` — AdaptivePathRequest, AdaptivePathResponse, RecommendedChapter, PremiumAccessDenied, UpgradePrompt, InsufficientDataError, CostCeilingReached, ServiceUnavailableError (matching contracts/openapi.yaml)
- [x] T011 [P] Create usage Pydantic schemas in `backend/src/schemas/usage.py` — UsageSummaryResponse, UsageDetailsResponse, UsageDetailRecord (matching contracts/openapi.yaml)

### Core Services

- [x] T012 Create LLM service abstraction in `backend/src/services/llm_service.py` — thin wrapper around `anthropic.AsyncAnthropic`; method: `generate(system_prompt, user_message) → LLMResponse(text, input_tokens, output_tokens)`; handle API errors → raise `LLMServiceError`; singleton pattern per quickstart.md

### Computed Data Models

- [x] T013 [P] Create LearningProfile, QuizScoreEntry, ChapterProgressEntry Pydantic models in `backend/src/schemas/premium.py` (or separate file `backend/src/schemas/learning_profile.py`) — computed views per data-model.md

### Router Registration

- [x] T014 Create premium sub-router skeleton in `backend/src/api/premium/router.py` with `/premium` prefix and `Premium` tag
- [x] T015 Register premium router in `backend/src/api/router.py` — single include line: `api_router.include_router(premium_router, prefix="/premium", tags=["Premium"])`

**Checkpoint**: Foundation ready — models, schemas, LLM abstraction, and router skeleton in place. User story implementation can now begin.

---

## Phase 3: User Story 2 — Premium Access Gating (Priority: P1)

**Goal**: Verify only Pro-tier (or higher) subscribers can access premium features. Free/Premium/expired users are denied with appropriate messages.

**Independent Test**: Attempt access with Free, Premium, Pro, and expired-Pro accounts; verify correct 200/403 responses.

**Why US2 before US1**: Access gating is a cross-cutting dependency — US1 (path generation) requires the tier-check middleware to be in place.

### Tests for User Story 2 ⚠️

> **Write these tests FIRST, ensure they FAIL before implementation**

- [x] T016 [P] [US2] Contract tests for PremiumAccessDenied schema (403 response with error, detail, required_tier, upgrade_prompt, renewal_required) in `backend/tests/contract/test_premium_contracts.py`
- [x] T017 [P] [US2] Integration tests for tier gating in `backend/tests/integration/test_premium_access.py` — scenarios: (1) Free user → 403 with upgrade prompt, (2) Premium user → 403 explaining Pro-tier required, (3) Pro user with active subscription → 200, (4) Pro user with expired subscription → 403 with renewal prompt

### Implementation for User Story 2

- [x] T018 [US2] Implement Pro-tier checking dependency in `backend/src/api/premium/router.py` (or `backend/src/api/premium/dependencies.py`) — FastAPI Depends that checks User.subscription_tier >= Pro AND subscription_expires_at is null or in the future; returns PremiumAccessDenied with UpgradePrompt for Free/Premium, renewal prompt for expired Pro
- [x] T019 [US2] Wire tier-check dependency into premium router so all `/premium/*` endpoints require Pro+ access
- [x] T020 [US2] Verify all 4 integration test scenarios pass (Free→403, Premium→403, Pro→200, Expired→403)

**Checkpoint**: Premium access gating is fully functional. Any `/premium/*` endpoint is now protected.

---

## Phase 4: User Story 1 — Request Personalized Learning Path (Priority: P1) 🎯 MVP

**Goal**: Pro user with quiz history requests a personalized learning path and receives AI-generated recommendations with reasoning, focus areas, and estimated study time.

**Independent Test**: Pro user with ≥2 completed quizzes requests adaptive path and receives personalized recommendation with chapters, focus areas, time estimate, and reasoning.

### Tests for User Story 1 ⚠️

> **Write these tests FIRST, ensure they FAIL before implementation**

- [x] T021 [P] [US1] Contract tests for AdaptivePathRequest/AdaptivePathResponse, RecommendedChapter, InsufficientDataError, ServiceUnavailableError schemas in `backend/tests/contract/test_premium_contracts.py`
- [x] T022 [P] [US1] Integration tests for POST /premium/adaptive-path in `backend/tests/integration/test_adaptive_path_api.py` — scenarios: (1) Pro user with ≥2 quizzes → 200 with recommended_chapters, focus_areas, reasoning, estimated_study_time_minutes, generated_at, (2) Pro user with 0 quizzes → 422 with insufficient_data error + suggestions, (3) Pro user mastered all (90%+) → 200 with congratulations-style response, (4) LLM service unavailable → 503 with ai_service_unavailable error. All LLM calls mocked.
- [x] T023 [P] [US1] Unit tests for LearningProfile aggregation in `backend/tests/unit/test_adaptive_path_service.py` — test build_learning_profile computes quiz_scores, average_score, struggle_areas (score<70%), strengths (score≥90%), time_spent correctly from mock quiz_attempts + progress data
- [x] T024 [P] [US1] Unit tests for LLM service in `backend/tests/unit/test_llm_service.py` — test generate() returns LLMResponse with tokens; test API error → LLMServiceError; test JSON parse failure handling

### Implementation for User Story 1

- [x] T025 [US1] Implement `build_learning_profile(user_id, db)` in `backend/src/services/adaptive_path_service.py` — aggregate quiz_attempts and progress into LearningProfile; compute quiz_scores, average_score, struggle_areas, strengths, time_spent per data-model.md
- [x] T026 [US1] Implement LLM prompt construction in `backend/src/services/adaptive_path_service.py` — structured system prompt (educational tutor role, JSON output schema) + user message (quiz results, chapter progress, course structure) per research.md R8
- [x] T027 [US1] Implement `generate_path(user_id, focus_preference, db)` in `backend/src/services/adaptive_path_service.py` — orchestrate: validate ≥2 quizzes (else 422), build LearningProfile, check mastery (90%+ all → congratulations), construct prompt, call LLM, parse JSON response, return AdaptivePathResponse
- [x] T028 [US1] Implement POST /premium/adaptive-path endpoint in `backend/src/api/premium/adaptive_path.py` — accept AdaptivePathRequest, call AdaptivePathService.generate_path, handle LLMServiceError → 503, return AdaptivePathResponse
- [x] T029 [US1] Verify all integration and unit tests pass with mocked LLM (zero real API calls)

**Checkpoint**: Core MVP complete — Pro user can request and receive a personalized learning path. Independently testable.

---

## Phase 5: User Story 4 — Cost Ceiling Protection (Priority: P2)

**Goal**: Enforce monthly cost ceiling per user. Warn at 80%, block at 100%, reset on new billing cycle.

**Independent Test**: Simulate repeated requests until ceiling reached; verify warning at 80% and block at 100%.

**Why US4 before US3**: Usage tracking (US3) reads from UsageRecords that cost ceiling enforcement (US4) creates. US4 adds the log_usage step to the path generation flow, which US3 then queries.

### Tests for User Story 4 ⚠️

> **Write these tests FIRST, ensure they FAIL before implementation**

- [x] T030 [P] [US4] Contract tests for CostCeilingReached schema (429 response with error, detail, reset_date, current_usage_usd, monthly_limit_usd) in `backend/tests/contract/test_premium_contracts.py`
- [x] T031 [P] [US4] Unit tests for ceiling enforcement in `backend/tests/unit/test_usage_service.py` — test check_ceiling returns NORMAL when <80%, WARNING when 80-99%, BLOCKED when ≥100%; test log_usage creates UsageRecord with correct tokens/cost; test billing cycle reset (new month → fresh allowance)
- [x] T032 [P] [US4] Integration tests for cost ceiling in `backend/tests/integration/test_adaptive_path_api.py` — scenarios: (1) User at 80% ceiling → 200 with usage_warning in response, (2) User at 100% ceiling → 429 with cost_ceiling_reached error + reset_date, (3) New billing cycle → request succeeds normally

### Implementation for User Story 4

- [x] T033 [US4] Implement `UsageService` in `backend/src/services/usage_service.py` — methods: `check_ceiling(user_id, tier, db) → CeilingStatus(ok|warning|blocked, usage_pct, remaining)`, `log_usage(user_id, feature, input_tokens, output_tokens, cost, model_id, db) → UsageRecord`
- [x] T034 [US4] Implement billing cycle date computation in `backend/src/services/usage_service.py` — derive cycle_start from user subscription date; filter usage_records WHERE created_at >= cycle_start for monthly aggregation (per research.md R4/R5)
- [x] T035 [US4] Integrate ceiling check + usage logging into AdaptivePathService.generate_path in `backend/src/services/adaptive_path_service.py` — after tier check: check_ceiling → if BLOCKED return 429, after LLM response: log_usage, if WARNING include usage_warning in response
- [x] T036 [US4] Verify all ceiling-related integration and unit tests pass

**Checkpoint**: Cost ceiling protection is active. Users are warned at 80% and blocked at 100%.

---

## Phase 6: User Story 3 — View Premium Feature Usage (Priority: P2)

**Goal**: Pro user can view monthly usage summary (requests, tokens, cost, remaining allowance) and detailed breakdown by feature/date.

**Independent Test**: Pro user views usage dashboard after using premium features; verify accurate token/cost tracking.

### Tests for User Story 3 ⚠️

> **Write these tests FIRST, ensure they FAIL before implementation**

- [x] T037 [P] [US3] Contract tests for UsageSummaryResponse (billing dates, totals, remaining) and UsageDetailsResponse (paginated records) schemas in `backend/tests/contract/test_premium_contracts.py`
- [x] T038 [P] [US3] Integration tests for GET /premium/usage in `backend/tests/integration/test_usage_api.py` — scenarios: (1) Pro user with usage this month → 200 with correct totals, (2) Pro user with no usage → 200 with zero values + full allowance, (3) Free user → 403
- [x] T039 [P] [US3] Integration tests for GET /premium/usage/details in `backend/tests/integration/test_usage_api.py` — scenarios: (1) Pro user → paginated records sorted by date, (2) Pagination params (page=2, per_page=5) work correctly, (3) Breakdown by feature type and date

### Implementation for User Story 3

- [x] T040 [US3] Implement `get_summary(user_id, db) → UsageSummaryResponse` in `backend/src/services/usage_service.py` — aggregate usage_records for current billing cycle: COUNT, SUM(input_tokens), SUM(output_tokens), SUM(cost_usd); compute remaining from CostCeiling; compute usage_percentage
- [x] T041 [US3] Implement `get_details(user_id, page, per_page, db) → UsageDetailsResponse` in `backend/src/services/usage_service.py` — paginated query of usage_records for current billing cycle, ordered by created_at DESC
- [x] T042 [US3] Implement GET /premium/usage endpoint in `backend/src/api/premium/usage.py` — call UsageService.get_summary, return UsageSummaryResponse
- [x] T043 [US3] Implement GET /premium/usage/details endpoint in `backend/src/api/premium/usage.py` — accept page/per_page query params, call UsageService.get_details, return UsageDetailsResponse
- [x] T044 [US3] Verify all usage-related integration tests pass

**Checkpoint**: Usage tracking is fully functional. Pro users can view summary and detailed breakdowns.

---

## Phase 7: User Story 5 — Explicit User Initiation (Priority: P3)

**Goal**: Ensure AI features are ONLY triggered by explicit user action — never automatically or in background.

**Independent Test**: Verify no background processes, auto-triggers, or event listeners invoke adaptive path generation.

### Tests for User Story 5 ⚠️

> **Write these tests FIRST, ensure they FAIL before implementation**

- [x] T045 [P] [US5] Integration tests for explicit initiation in `backend/tests/integration/test_explicit_initiation.py` — scenarios: (1) Verify no event handlers or signals auto-trigger LLM calls on quiz completion, (2) Verify no background tasks or scheduled jobs invoke adaptive path, (3) Verify adaptive path endpoint requires explicit POST (not triggered by GET /chapters or POST /quizzes/submit)

### Implementation for User Story 5

- [x] T046 [US5] Audit and verify that AdaptivePathService is ONLY called from POST /premium/adaptive-path endpoint — no event listeners, no signal handlers, no background tasks reference it in `backend/src/`
- [x] T047 [US5] Add code comment/docstring on `generate_path()` in `backend/src/services/adaptive_path_service.py` documenting FR-004 (explicit user initiation only) as a design constraint
- [x] T048 [US5] Verify all explicit initiation tests pass

**Checkpoint**: Explicit user initiation constraint is verified and documented.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Error handling, Phase 1 isolation verification, coverage, edge cases

- [x] T049 [P] Add graceful error handling for LLM JSON parse failures in `backend/src/services/adaptive_path_service.py` — if LLM returns non-JSON, raise LLMServiceError (no partial/stale results per edge case)
- [x] T050 [P] Add integration test verifying Phase 1 APIs (/chapters/*, /quizzes/*, /progress/*) are unaffected by premium feature addition in `backend/tests/integration/test_phase1_isolation.py`
- [x] T051 [P] Add test fixtures for premium features in `backend/tests/conftest.py` — Pro user factory, mock_llm_service fixture, sample UsageRecords, CostCeiling seed data
- [x] T052 Run full test suite with coverage: `pytest --cov=src --cov-report=html` — verify ≥80% coverage across all premium feature code
- [x] T053 Run quickstart.md verification checklist — all 10 items must pass
- [x] T054 [P] Validate all Pydantic schemas against contracts/openapi.yaml — field names, types, required fields match exactly

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Phase 1 — BLOCKS all user stories
- **US2 Access Gating (Phase 3)**: Depends on Phase 2 — BLOCKS US1 (path generation needs tier check)
- **US1 Learning Path (Phase 4)**: Depends on Phase 2 + Phase 3 (US2) — 🎯 MVP milestone
- **US4 Cost Ceiling (Phase 5)**: Depends on Phase 2 — can start after Phase 2 independently, but integrates with US1
- **US3 Usage Viewing (Phase 6)**: Depends on Phase 2 + Phase 5 (US4 creates the usage records US3 reads)
- **US5 Explicit Initiation (Phase 7)**: Depends on Phase 4 (US1 must exist to verify it's only called explicitly)
- **Polish (Phase 8)**: Depends on all user stories complete

### User Story Dependencies

```
Phase 1: Setup
    ↓
Phase 2: Foundational (models, schemas, LLM service, router)
    ↓
Phase 3: US2 - Access Gating (P1) ← tier-check dependency
    ↓
Phase 4: US1 - Learning Path (P1) 🎯 MVP ← uses tier-check from US2
    ↓ (also depends on Phase 2 directly)
Phase 5: US4 - Cost Ceiling (P2) ← integrates into US1 flow
    ↓
Phase 6: US3 - Usage Viewing (P2) ← reads UsageRecords from US4
    ↓
Phase 7: US5 - Explicit Initiation (P3) ← verifies US1 constraints
    ↓
Phase 8: Polish
```

### Within Each User Story

1. Tests MUST be written and FAIL before implementation
2. Models before services
3. Services before endpoints
4. Core implementation before integration
5. Verify tests pass before marking story complete

### Parallel Opportunities

- **Phase 2**: T005, T006, T007 (models) can run in parallel; T010, T011 (schemas) in parallel; T013 in parallel with schemas
- **Phase 3**: T016, T017 (US2 tests) in parallel
- **Phase 4**: T021, T022, T023, T024 (US1 tests) all in parallel
- **Phase 5**: T030, T031, T032 (US4 tests) all in parallel
- **Phase 6**: T037, T038, T039 (US3 tests) all in parallel
- **Phase 8**: T049, T050, T051, T054 all in parallel

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together (TDD RED phase):
Task: "Contract tests for adaptive path schemas in backend/tests/contract/test_premium_contracts.py"
Task: "Integration tests for POST /premium/adaptive-path in backend/tests/integration/test_adaptive_path_api.py"
Task: "Unit tests for LearningProfile aggregation in backend/tests/unit/test_adaptive_path_service.py"
Task: "Unit tests for LLM service in backend/tests/unit/test_llm_service.py"

# Then implement sequentially (TDD GREEN phase):
Task: "build_learning_profile" → "LLM prompt" → "generate_path" → "endpoint"
```

---

## Implementation Strategy

### MVP First (US2 + US1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: US2 — Access Gating
4. Complete Phase 4: US1 — Learning Path Generation
5. **STOP and VALIDATE**: Pro user can request and receive personalized path
6. Deploy/demo if ready

### Incremental Delivery

1. Setup + Foundational → Foundation ready
2. Add US2 (Access Gating) → Test independently → Tier protection active
3. Add US1 (Learning Path) → Test independently → **MVP!** 🎯
4. Add US4 (Cost Ceiling) → Test independently → Cost protection active
5. Add US3 (Usage Viewing) → Test independently → Transparency complete
6. Add US5 (Explicit Initiation) → Verify constraints → Feature complete
7. Polish → Coverage ≥ 80% → Ready for release

### Key Risk: LLM Mocking

All tests mock `llm_service.generate()` — zero real API calls in the test suite. The mock fixture in `conftest.py` (T051) returns a valid JSON response matching AdaptivePathResponse schema. Integration tests verify the full flow with mocked LLM + real DB.

---

## Notes

- [P] tasks = different files, no dependencies on in-progress tasks
- [Story] label maps each task to its user story for traceability
- Each user story is independently completable and testable
- TDD: Write tests → verify FAIL → implement → verify PASS → refactor
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- All LLM calls mocked in tests — `ANTHROPIC_API_KEY` not required for testing
