# Tasks: ChatGPT App Integration

**Input**: Design documents from `/specs/007-chatgpt-app-integration/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/chatgpt-openapi.yaml, contracts/system-prompt.md, skills/*.SKILL.md

**Tests**: Included — TDD is mandatory per project constitution. Backend changes follow Red-Green-Refactor. Static configuration files are validated by contract tests.

**Organization**: Tasks grouped by user story. Backend infrastructure (middleware, CORS, config) is foundational. ChatGPT app configuration (manifest, schema, prompt) is organized per user story to enable incremental delivery.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

---

## Phase 1: Setup

**Purpose**: Create directory structure and project scaffolding for the ChatGPT app integration

- [x] T001 Create `chatgpt-app/` directory structure at project root with subdirectories per plan.md
- [x] T002 [P] Add `CHATGPT_API_KEY` and ChatGPT CORS origins to `backend/.env.example` with placeholder values
- [x] T003 [P] Add PyYAML dependency to `backend/requirements.txt` (needed for YAML→JSON schema conversion)

---

## Phase 2: Foundational (Backend Infrastructure)

**Purpose**: API key auth middleware, config updates, CORS updates, and schema-serving endpoint. These MUST be complete before any ChatGPT action can be tested.

**CRITICAL**: No user story work can begin until this phase is complete.

### Tests (RED phase — write first, verify they FAIL)

- [x] T004 [P] Write unit tests for API key auth middleware in `backend/tests/unit/test_api_key_auth.py` — test valid key returns 200, invalid key returns 401, missing key returns 401, health endpoint skips auth, OpenAPI docs endpoint skips auth
- [x] T005 [P] Write unit tests for ChatGPT schema endpoint in `backend/tests/unit/test_chatgpt_schema.py` — test `GET /openapi-chatgpt.json` returns valid JSON with correct OpenAPI structure, returns 8 operations, caches in memory
- [x] T006 [P] Write integration tests for CORS in `backend/tests/integration/test_chatgpt_cors.py` — test `https://chat.openai.com` and `https://chatgpt.com` are in allowed origins, preflight OPTIONS returns correct headers

### Implementation (GREEN phase — make tests pass)

- [x] T007 Add `chatgpt_api_key: str = ""` setting to `backend/src/config.py` in the Settings class
- [x] T008 Implement API key auth middleware in `backend/src/middleware/api_key_auth.py` — validate `Authorization: Bearer <key>` header against `CHATGPT_API_KEY` env var, skip auth for `/health` and `/docs` and `/openapi.json` paths, return 401 with clear error message for invalid/missing key
- [x] T009 Register API key auth middleware in `backend/src/main.py` — add middleware to FastAPI app
- [x] T010 Update CORS configuration in `backend/src/main.py` — add `https://chat.openai.com` and `https://chatgpt.com` to allowed origins
- [x] T011 Implement ChatGPT schema endpoint in `backend/src/api/chatgpt_schema.py` — `GET /openapi-chatgpt.json` loads `chatgpt-app/openapi-chatgpt.yaml`, converts YAML→JSON, caches in memory, returns `application/json`
- [x] T012 Register ChatGPT schema route in `backend/src/api/router.py` — add `chatgpt_schema` router to the main API router

**Checkpoint**: Backend infrastructure ready. API key auth, CORS, and schema endpoint all functional. All T004–T006 tests pass.

---

## Phase 3: User Story 1 — Student Learns a Chapter (Priority: P1) MVP

**Goal**: Student can ask to learn about a topic; ChatGPT calls `getChapterContent` and `getNextChapter` to retrieve and present content with the concept-explainer skill active.

**Independent Test**: Request any chapter via ChatGPT; verify tutor explains content clearly with proper formatting, encouragement, and offers to continue to the next chapter.

### Tests

- [x] T013 [P] [US1] Write contract test validating `getChapterContent` and `getNextChapter` operation definitions in the OpenAPI schema match backend endpoints in `backend/tests/contract/test_openapi_contract.py` — validate operationIds, parameters, response schemas against `GET /chapters/{chapter_id}` and `GET /chapters/{chapter_id}/next`
- [x] T014 [P] [US1] Write integration test for chapter action endpoints in `backend/tests/integration/test_chatgpt_actions.py` — test `GET /chapters/{chapter_id}` returns chapter content with API key auth, test `GET /chapters/{chapter_id}/next` returns next chapter info

### Implementation

- [x] T015 [P] [US1] Add `getChapterContent` and `getNextChapter` operation definitions to `chatgpt-app/openapi-chatgpt.yaml` — copy from `specs/007-chatgpt-app-integration/contracts/chatgpt-openapi.yaml`, replace server URL placeholder with production URL variable
- [x] T016 [US1] Create system prompt file `chatgpt-app/system-prompt.txt` with Role, Personality, Core Capabilities sections and the **Concept Explainer** skill from `specs/007-chatgpt-app-integration/skills/concept-explainer.SKILL.md` — include grounding rules, conversation guidelines, and error handling for chapter-not-found
- [x] T017 [US1] Add `ChapterContent` and `NextChapterResponse` component schemas to `chatgpt-app/openapi-chatgpt.yaml` — include `ErrorResponse` schema and `ApiKeyAuth` security scheme

**Checkpoint**: US1 fully functional. Chapter content delivery and navigation work through ChatGPT Actions. Concept-explainer skill active. Contract and integration tests pass.

---

## Phase 4: User Story 2 — Student Takes a Quiz (Priority: P1)

**Goal**: Student can request a quiz; ChatGPT calls `getChapterQuiz` to get questions, presents them one at a time with encouragement, calls `submitQuiz` to grade, and delivers results with constructive feedback.

**Independent Test**: Request a quiz, answer questions, verify grading results and per-question feedback are delivered correctly with the quiz-master skill.

### Tests

- [x] T018 [P] [US2] Extend contract test in `backend/tests/contract/test_openapi_contract.py` — validate `getChapterQuiz` and `submitQuiz` operation definitions match `GET /chapters/{chapter_id}/quiz` and `POST /quizzes/{quiz_id}/submit` endpoints
- [x] T019 [P] [US2] Extend integration test in `backend/tests/integration/test_chatgpt_actions.py` — test quiz retrieval returns questions without answers, test quiz submission returns graded results with per-question feedback

### Implementation

- [x] T020 [P] [US2] Add `getChapterQuiz` and `submitQuiz` operation definitions to `chatgpt-app/openapi-chatgpt.yaml` — include `X-User-ID` header parameter for quiz submission
- [x] T021 [US2] Add **Quiz Master** skill to `chatgpt-app/system-prompt.txt` from `specs/007-chatgpt-app-integration/skills/quiz-master.SKILL.md` — include quiz flow structure (one question at a time), encouragement phrases, error handling for quiz-not-found and submission failure
- [x] T022 [P] [US2] Add `QuizResponse`, `QuizSubmission`, and `QuizResult` component schemas to `chatgpt-app/openapi-chatgpt.yaml`

**Checkpoint**: US1 + US2 complete. Core educational delivery (teach + quiz) fully functional. This is the MVP.

---

## Phase 5: User Story 3 — Student Checks Progress (Priority: P2)

**Goal**: Student asks about their progress; ChatGPT calls `getUserProgress` and `getUserStreak` to fetch data and presents it with celebratory messaging via the progress-motivator skill.

**Independent Test**: Ask "how am I doing?" and verify completion percentage, chapters completed, quiz scores, streak data, and motivational messaging are displayed.

### Tests

- [x] T023 [P] [US3] Extend contract test in `backend/tests/contract/test_openapi_contract.py` — validate `getUserProgress` and `getUserStreak` operation definitions match `GET /users/{user_id}/progress` and `GET /users/{user_id}/streak` endpoints
- [x] T024 [P] [US3] Extend integration test in `backend/tests/integration/test_chatgpt_actions.py` — test progress retrieval returns completion metrics, test streak retrieval returns current and longest streak

### Implementation

- [x] T025 [P] [US3] Add `getUserProgress` and `getUserStreak` operation definitions to `chatgpt-app/openapi-chatgpt.yaml` — include `user_id` path parameter
- [x] T026 [US3] Add **Progress Motivator** skill to `chatgpt-app/system-prompt.txt` from `specs/007-chatgpt-app-integration/skills/progress-motivator.SKILL.md` — include celebration levels (minor, milestone, major), streak celebration, returning-after-absence messaging
- [x] T027 [P] [US3] Add `OverallProgressResponse` and `StreakResponse` component schemas to `chatgpt-app/openapi-chatgpt.yaml`

**Checkpoint**: US3 complete. Students can view progress with motivational framing.

---

## Phase 6: User Story 4 — Student Searches for Content (Priority: P2)

**Goal**: Student searches for a topic; ChatGPT calls `searchContent` and presents relevant chapter sections with context.

**Independent Test**: Search for a keyword and verify relevant content sections are returned with context snippets, chapter references, and relevance ranking.

### Tests

- [x] T028 [P] [US4] Extend contract test in `backend/tests/contract/test_openapi_contract.py` — validate `searchContent` operation definition matches `GET /search` endpoint with query parameters (`q`, `course_id`, `page`, `page_size`)
- [x] T029 [P] [US4] Extend integration test in `backend/tests/integration/test_chatgpt_actions.py` — test search returns results with snippets and relevance scores, test empty search returns helpful message

### Implementation

- [x] T030 [P] [US4] Add `searchContent` operation definition to `chatgpt-app/openapi-chatgpt.yaml` — include all query parameters with constraints (minLength, maxLength, pagination)
- [x] T031 [US4] Add search behavior instructions to `chatgpt-app/system-prompt.txt` — instruct tutor to present search results ranked by relevance, offer to explain any result, handle no-results with alternative suggestions
- [x] T032 [P] [US4] Add `SearchResponse` component schema to `chatgpt-app/openapi-chatgpt.yaml`

**Checkpoint**: US4 complete. Content discovery works through ChatGPT search action.

---

## Phase 7: User Story 5 — Premium Content Access Control (Priority: P2)

**Goal**: Free users attempting to access premium content receive a graceful upgrade prompt; premium users access all content without interruption.

**Independent Test**: Attempt to access a premium chapter as a free user and verify access is gated with a friendly, non-pushy upgrade prompt.

### Tests

- [x] T033 [P] [US5] Extend contract test in `backend/tests/contract/test_openapi_contract.py` — validate `checkAccess` operation definition matches `GET /access/check` endpoint with `user_id` and `chapter_id` query parameters
- [x] T034 [P] [US5] Extend integration test in `backend/tests/integration/test_chatgpt_actions.py` — test free user access denied returns upgrade prompt, test premium user access allowed returns seamlessly

### Implementation

- [x] T035 [P] [US5] Add `checkAccess` operation definition to `chatgpt-app/openapi-chatgpt.yaml` — include both query parameters
- [x] T036 [US5] Add premium access handling instructions to `chatgpt-app/system-prompt.txt` — instruct tutor to call `checkAccess` before serving premium content, present upgrade prompts in a friendly educational-focused tone, never be pushy
- [x] T037 [P] [US5] Add `AccessDecision` component schema to `chatgpt-app/openapi-chatgpt.yaml` — include `upgrade_prompt` nested object

**Checkpoint**: US5 complete. Freemium gating works with appropriate messaging.

---

## Phase 8: User Story 6 — Socratic Learning Assistance (Priority: P3)

**Goal**: When a student is stuck, the tutor uses the Socratic method — asking guiding questions instead of giving direct answers — to help them discover solutions themselves.

**Independent Test**: Say "I'm stuck on this problem" and verify the tutor asks guiding questions rather than providing direct answers, provides hints after 3 questions, and celebrates discovery.

### Tests

- [x] T038 [US6] Write validation test in `backend/tests/unit/test_system_prompt_validation.py` — validate system prompt contains all 4 skill sections, all 8 action references, grounding rules, error handling, and conversation starters

### Implementation

- [x] T039 [US6] Add **Socratic Tutor** skill to `chatgpt-app/system-prompt.txt` from `specs/007-chatgpt-app-integration/skills/socratic-tutor.SKILL.md` — include Socratic method steps, question types (clarifying, probing, assumption, leading), escalation path (hints after 3 questions), celebration of discovery

**Checkpoint**: All 6 user stories complete. All 4 skills embedded in system prompt.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: App manifest, documentation, final validation, and production readiness

- [x] T040 [P] Create app manifest file `chatgpt-app/manifest.yaml` with app name "Course Companion", description, API key auth config, schema URL, and 4 conversation starters per `specs/007-chatgpt-app-integration/data-model.md`
- [x] T041 [P] Create GPT Builder setup guide `chatgpt-app/README.md` with step-by-step instructions for creating the Custom GPT per `specs/007-chatgpt-app-integration/quickstart.md`
- [x] T042 [P] Add `ChatGPTErrorResponse` Pydantic schema to `backend/src/schemas/errors.py` per data-model.md — fields: `error`, `message`, `suggestion`
- [x] T043 Finalize `chatgpt-app/openapi-chatgpt.yaml` — verify all 8 operations present, all descriptions under 300 chars, all parameter descriptions under 700 chars, `security` section references `ApiKeyAuth`
- [ ] T044 Run full test suite with coverage: `pytest backend/tests/ -v --cov=src --cov-report=term-missing` — verify all tests pass and coverage >= 80%
- [x] T045 Validate system prompt completeness — confirm all 4 skills (concept-explainer, quiz-master, socratic-tutor, progress-motivator) are embedded, all 8 actions referenced, grounding rules present, error handling covers all edge cases from spec.md
- [ ] T046 Run `specs/007-chatgpt-app-integration/quickstart.md` manual test matrix (9 scenarios) — document results

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **User Stories (Phases 3–8)**: All depend on Foundational phase completion
  - US1 (P1) and US2 (P1) can proceed in parallel after Foundational
  - US3, US4, US5 (P2) can proceed in parallel after Foundational
  - US6 (P3) can start after Foundational (no dependency on other stories)
- **Polish (Phase 9)**: Depends on all user story phases being complete

### User Story Dependencies

- **US1 (Chapter Learning)**: Independent — no cross-story dependencies
- **US2 (Quiz Taking)**: Independent — no cross-story dependencies
- **US3 (Progress Tracking)**: Independent — no cross-story dependencies
- **US4 (Content Search)**: Independent — no cross-story dependencies
- **US5 (Access Control)**: Independent — no cross-story dependencies
- **US6 (Socratic Learning)**: Independent — no cross-story dependencies

### Within Each User Story

1. Tests (RED) MUST be written and FAIL before implementation
2. OpenAPI schema additions and system prompt skills can be parallel
3. Contract tests validate schema; integration tests validate endpoints
4. Story complete when tests pass

### Parallel Opportunities

- T002, T003 can run in parallel (Setup phase)
- T004, T005, T006 can run in parallel (Foundational tests)
- T013, T014 can run in parallel (US1 tests)
- T015, T017 can run in parallel (US1 schema work)
- US1 and US2 can run in parallel (both P1, independent files)
- US3, US4, US5 can all run in parallel (all P2, independent sections)
- T040, T041, T042 can run in parallel (Polish phase, different files)

---

## Parallel Example: User Story 1 + User Story 2

```bash
# Launch US1 and US2 tests in parallel:
Task: "T013 [US1] Contract test for chapter actions in backend/tests/contract/test_openapi_contract.py"
Task: "T018 [US2] Contract test for quiz actions in backend/tests/contract/test_openapi_contract.py"

# Launch US1 and US2 schema additions in parallel:
Task: "T015 [US1] Add chapter operations to chatgpt-app/openapi-chatgpt.yaml"
Task: "T020 [US2] Add quiz operations to chatgpt-app/openapi-chatgpt.yaml"
```

---

## Implementation Strategy

### MVP First (US1 + US2 = Core Education)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: US1 — Chapter Learning
4. Complete Phase 4: US2 — Quiz Taking
5. **STOP and VALIDATE**: Test US1 + US2 independently. This is the MVP.
6. Deploy/demo if ready

### Incremental Delivery

1. Setup + Foundational → Backend infrastructure ready
2. US1 + US2 → Core education (teach + quiz) → Deploy MVP
3. US3 → Progress tracking with motivation → Deploy
4. US4 → Content search → Deploy
5. US5 → Premium access gating → Deploy
6. US6 → Socratic tutoring mode → Deploy
7. Polish → Final validation and documentation → Production ready

### Single Developer Strategy

Follow phases sequentially in priority order: Setup → Foundational → US1 → US2 → US3 → US4 → US5 → US6 → Polish

---

## Summary

| Metric | Count |
|--------|-------|
| **Total Tasks** | 46 |
| **Setup Tasks** | 3 (T001–T003) |
| **Foundational Tasks** | 9 (T004–T012) |
| **US1 Tasks** | 5 (T013–T017) |
| **US2 Tasks** | 5 (T018–T022) |
| **US3 Tasks** | 5 (T023–T027) |
| **US4 Tasks** | 5 (T028–T032) |
| **US5 Tasks** | 5 (T033–T037) |
| **US6 Tasks** | 2 (T038–T039) |
| **Polish Tasks** | 7 (T040–T046) |
| **Parallelizable Tasks** | 30 (marked [P]) |
| **MVP Scope** | US1 + US2 (Phases 1–4, 22 tasks) |

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps task to specific user story for traceability
- OpenAPI schema (`chatgpt-app/openapi-chatgpt.yaml`) is built incrementally per user story — each phase adds its operations and schemas
- System prompt (`chatgpt-app/system-prompt.txt`) is built incrementally — each user story adds its skill section
- Backend changes (Phase 2) are standard TDD with pytest
- Static configuration validation is done via contract tests
- Manual conversation testing (T046) uses the 9-scenario test matrix from quickstart.md
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
