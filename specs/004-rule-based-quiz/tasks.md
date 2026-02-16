# Tasks: Rule-Based Quiz System

**Input**: Design documents from `/specs/004-rule-based-quiz/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/openapi.yaml, quickstart.md

**Tests**: TDD is MANDATORY per CLAUDE.md. Tests are written FIRST (RED), then implementation (GREEN), then REFACTOR. Minimum 80% coverage.

**Organization**: Tasks grouped by user story for independent implementation and testing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Web app (backend)**: `backend/src/`, `backend/tests/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Extend existing project structure with quiz-specific modules

- [x] T001 Create quiz Pydantic schemas file at `backend/src/schemas/quiz.py` with QuestionType enum, QuestionOptionResponse, QuestionResponse, QuizResponse, QuizSubmission, QuestionFeedback, QuizResult, AttemptSummary, and AttemptHistoryResponse schemas per `data-model.md` Pydantic API Schemas section
- [x] T002 Create QuizAttempt SQLAlchemy model at `backend/src/models/quiz_attempt.py` with user_id, quiz_id, submitted_answers (JSONB), score, passed fields and Quiz/User relationships per `data-model.md` Entity: QuizAttempt section
- [x] T003 Update Quiz model at `backend/src/models/quiz.py` to add `attempts` relationship (`relationship("QuizAttempt", back_populates="quiz", cascade="all, delete-orphan")`)
- [x] T004 Register QuizAttempt in `backend/src/models/__init__.py` (add import and `__all__` entry)
- [x] T005 Create Alembic migration for `quiz_attempts` table at `backend/alembic/versions/` with user_id, quiz_id, submitted_answers, score, passed, created_at columns and indexes per `data-model.md` Database Migration section

**Checkpoint**: Schema, model, and migration infrastructure ready for quiz feature implementation

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core quiz grading service — pure function logic that ALL user stories depend on

**CRITICAL**: No user story endpoint work can begin until grading service is tested and passing

### Tests for Foundational Phase (TDD — RED first)

> **Write these tests FIRST, ensure they FAIL before implementation**

- [x] T006 [P] Write unit tests for `grade_answer()` in `backend/tests/unit/test_quiz_service.py` covering: multiple_choice correct/incorrect/case-insensitive, true_false correct boolean/string/incorrect, fill_in_blank exact/case-insensitive/whitespace-trimmed, None answer returns False, unknown question_type returns False
- [x] T007 [P] Write unit tests for `grade_quiz()` in `backend/tests/unit/test_quiz_service.py` covering: perfect score (100%, passed=True), failing score (0%, passed=False), partial score with correct rounding, missing answers graded as incorrect, empty submission graded as all wrong, custom passing_score threshold
- [x] T008 [P] Write unit tests for `validate_submission_questions()` in `backend/tests/unit/test_quiz_service.py` covering: all valid IDs returns empty list, invalid IDs returned in list, mix of valid and invalid IDs, empty submission returns empty list

### Implementation for Foundational Phase (TDD — GREEN)

- [x] T009 Implement `grade_answer()` pure function in `backend/src/services/quiz_service.py` with exact-match grading per question type (multiple_choice: case-insensitive option ID, true_false: boolean equality with string handling, fill_in_blank: case-insensitive whitespace-trimmed match) — make T006 tests pass
- [x] T010 Implement `grade_quiz()` pure function in `backend/src/services/quiz_service.py` that iterates questions, calls `grade_answer()`, computes percentage score, determines pass/fail against passing_score, and returns feedback array — make T007 tests pass
- [x] T011 Implement `validate_submission_questions()` pure function in `backend/src/services/quiz_service.py` that returns list of question IDs in submission that don't exist in quiz — make T008 tests pass

**Checkpoint**: Grading service fully tested and passing. All grading is deterministic — same inputs always produce same outputs. Zero LLM calls.

---

## Phase 3: User Story 1 — Student Takes a Chapter Quiz (Priority: P1) MVP

**Goal**: Student retrieves quiz for a chapter (answers hidden), submits answers, receives graded result with score, pass/fail, and per-question feedback.

**Independent Test**: Fetch quiz via GET /chapters/{chapter_id}/quiz, submit answers via POST /quizzes/{quiz_id}/submit, verify graded results with score, pass/fail, and feedback returned.

### Tests for User Story 1 (TDD — RED first)

> **Write these tests FIRST, ensure they FAIL before implementation**

- [x] T012 [P] [US1] Write contract tests in `backend/tests/contract/test_quiz_contract.py` validating: QuizResponse schema matches openapi.yaml (id, chapter_id, title, passing_score, question_count, questions without correct_answer/explanation), QuizSubmission schema accepts dict[str, str|bool], QuizResult schema includes attempt_id, quiz_id, score, passed, passing_score, total_questions, correct_count, per_question_feedback, QuestionFeedback schema includes question_id, submitted_answer, correct_answer, is_correct, explanation
- [x] T013 [P] [US1] Write integration tests for GET /chapters/{chapter_id}/quiz in `backend/tests/integration/test_quiz_api.py` covering: returns 200 with quiz (answers hidden), questions have id/question_type/prompt/options but NOT correct_answer/explanation, returns 404 with "no_quiz_for_chapter" error when chapter has no quiz, returns 404 when chapter_id does not exist
- [x] T014 [P] [US1] Write integration tests for POST /quizzes/{quiz_id}/submit in `backend/tests/integration/test_quiz_api.py` covering: returns 200 with graded result (score, passed, per_question_feedback, attempt_id), correct answers yield 100% score and passed=True, incorrect answers yield appropriate score and passed=False, returns 404 when quiz_id does not exist, returns 400 with invalid_question_ids error for unknown question IDs, missing answers graded as incorrect, empty submission returns 0% score

### Implementation for User Story 1 (TDD — GREEN)

- [x] T015 [US1] Create quiz API route file at `backend/src/api/quiz.py` with `router = APIRouter(tags=["Quiz"])` and helper function `_quiz_to_response()` that converts Quiz model to QuizResponse (stripping correct_answer and explanation from questions)
- [x] T016 [US1] Implement `GET /chapters/{chapter_id}/quiz` endpoint in `backend/src/api/quiz.py` that queries Quiz by chapter_id, returns 404 if not found, returns QuizResponse with answers hidden — make T013 tests pass
- [x] T017 [US1] Implement `POST /quizzes/{quiz_id}/submit` endpoint in `backend/src/api/quiz.py` that retrieves quiz, validates question IDs (400 on invalid), calls `grade_quiz()`, persists QuizAttempt, returns QuizResult with attempt_id — make T014 tests pass
- [x] T018 [US1] Register quiz router in `backend/src/api/router.py` (import quiz router, `api_router.include_router(quiz_router)`)
- [x] T019 [US1] Add quiz test fixtures to `backend/tests/conftest.py`: sample quiz data (3 questions: multiple_choice, true_false, fill_in_blank), mock Quiz model factory, mock User ID header fixture

**Checkpoint**: Student can retrieve a quiz (answers hidden) and submit for graded results. Core quiz-taking flow is complete and independently testable.

---

## Phase 4: User Story 2 — Quiz Attempt Tracking (Priority: P2)

**Goal**: Quiz attempts are persisted in the database and students can query their attempt history for a specific quiz.

**Independent Test**: Submit a quiz, then query GET /users/{user_id}/quizzes/{quiz_id}/attempts and verify all attempts returned with scores, timestamps, and best_score computed.

### Tests for User Story 2 (TDD — RED first)

> **Write these tests FIRST, ensure they FAIL before implementation**

- [x] T020 [P] [US2] Write contract tests in `backend/tests/contract/test_quiz_contract.py` validating: AttemptSummary schema (id, quiz_id, score, passed, created_at), AttemptHistoryResponse schema (quiz_id, quiz_title, passing_score, attempts, best_score, attempt_count)
- [x] T021 [P] [US2] Write integration tests for GET /users/{user_id}/quizzes/{quiz_id}/attempts in `backend/tests/integration/test_quiz_api.py` covering: returns 200 with empty attempts list for new user, returns attempts ordered by created_at DESC after submissions, best_score is correctly computed as max of all attempt scores, attempt_count matches number of submissions, returns 404 when quiz_id does not exist, multiple submissions create separate attempt records

### Implementation for User Story 2 (TDD — GREEN)

- [x] T022 [US2] Implement `GET /users/{user_id}/quizzes/{quiz_id}/attempts` endpoint in `backend/src/api/quiz.py` that queries QuizAttempt records for user+quiz, orders by created_at DESC, computes best_score and attempt_count, returns AttemptHistoryResponse — make T021 tests pass

**Checkpoint**: Quiz attempts are persisted (from US1 submit) and queryable via attempt history endpoint. Students can track their learning progress over time.

---

## Phase 5: User Story 3 — Multiple Question Types Support (Priority: P3)

**Goal**: Quizzes support multiple_choice, true_false, and fill_in_blank question types with type-specific grading logic.

**Independent Test**: Create quizzes with each question type, submit answers, verify each type is graded correctly per its rules.

### Tests for User Story 3 (TDD — RED first)

> **Write these tests FIRST, ensure they FAIL before implementation**

- [x] T023 [P] [US3] Write integration tests in `backend/tests/integration/test_quiz_api.py` for mixed question type grading: quiz with all 3 question types returns correct grading for each, multiple_choice graded by case-insensitive option ID match, true_false handles both boolean and string "true"/"false" inputs, fill_in_blank is case-insensitive and trims whitespace (e.g., "  PRINT  " matches "print"), per_question_feedback includes correct_answer and explanation for all types

### Implementation for User Story 3 (TDD — GREEN)

- [x] T024 [US3] Verify and extend `_quiz_to_response()` in `backend/src/api/quiz.py` to correctly handle all 3 question types: multiple_choice shows options array, true_false shows no options, fill_in_blank shows no options — make T023 tests pass
- [x] T025 [US3] Add edge case handling in `backend/src/services/quiz_service.py` for fill_in_blank with punctuation/special characters and true_false with string inputs like "True", "FALSE", "yes" (rejected — only "true"/"false" accepted)

**Checkpoint**: All 3 question types work correctly. System handles mixed-type quizzes with appropriate grading per type.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Edge case hardening, coverage validation, and final cleanup

- [x] T026 [P] Write edge case unit tests in `backend/tests/unit/test_quiz_service.py` for: quiz with 0 questions returns score 0, quiz with 50 questions grades within performance target, rounding behavior for scores like 1/3 (33%), 2/3 (67%)
- [x] T027 [P] Write integration tests in `backend/tests/integration/test_quiz_api.py` for edge cases: submit with extra question IDs (ignored, not in feedback), submit with only some answers (missing graded as wrong), submit empty answers object (all wrong), re-submission of same quiz creates new attempt (unlimited retakes)
- [x] T028 Run full test suite with coverage: `pytest --cov=src --cov-report=html --cov-fail-under=80` and verify quiz modules meet 80% minimum coverage gate
- [x] T029 Verify zero LLM imports in all quiz source files (`backend/src/api/quiz.py`, `backend/src/services/quiz_service.py`, `backend/src/schemas/quiz.py`, `backend/src/models/quiz_attempt.py`)
- [x] T030 Run `quickstart.md` verification checklist — confirm all items pass

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately. Extends existing 001 infrastructure.
- **Foundational (Phase 2)**: Depends on Phase 1 (schemas needed for service type hints). BLOCKS all user stories.
- **User Story 1 (Phase 3)**: Depends on Phase 2 (grading service). Core quiz flow.
- **User Story 2 (Phase 4)**: Depends on Phase 3 (submit endpoint creates attempts). Adds history query.
- **User Story 3 (Phase 5)**: Depends on Phase 2 (grading service). Can run in parallel with US2 if desired.
- **Polish (Phase 6)**: Depends on all user stories complete.

### User Story Dependencies

- **US1 (P1)**: Depends on Foundational → grading service. Core MVP.
- **US2 (P2)**: Depends on US1 → submit endpoint persists attempts. Adds retrieval.
- **US3 (P3)**: Depends on Foundational → grading service. Can parallel with US2.

### Within Each User Story

- Tests MUST be written and FAIL before implementation (TDD RED)
- Implementation makes tests pass (TDD GREEN)
- Models/schemas before services before endpoints
- Story complete before moving to next priority

### Parallel Opportunities

Within Phase 1:
- T001, T002 can run in parallel (different files)
- T003, T004 depend on T002 (import QuizAttempt)

Within Phase 2 (Tests):
- T006, T007, T008 can all run in parallel (same file but different test classes)

Within Phase 3 (US1 Tests):
- T012, T013, T014 can all run in parallel (different test files/classes)

Within Phase 4/5 (US2/US3):
- US2 and US3 test writing can run in parallel (different test sections)
- US3 implementation can parallel with US2 implementation (different endpoints)

---

## Parallel Example: User Story 1

```bash
# Launch all tests for US1 together (RED phase):
Task: "Contract test for quiz schemas in backend/tests/contract/test_quiz_contract.py"
Task: "Integration test for GET /chapters/{chapter_id}/quiz in backend/tests/integration/test_quiz_api.py"
Task: "Integration test for POST /quizzes/{quiz_id}/submit in backend/tests/integration/test_quiz_api.py"

# Then launch implementation (GREEN phase):
Task: "Create quiz API route file at backend/src/api/quiz.py"
Task: "Implement GET endpoint" (depends on route file)
Task: "Implement POST endpoint" (depends on route file)
Task: "Register router" (depends on endpoints)
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (schemas, model, migration)
2. Complete Phase 2: Foundational (grading service with full tests)
3. Complete Phase 3: User Story 1 (GET quiz + POST submit)
4. **STOP and VALIDATE**: Test US1 independently — student can take and grade a quiz
5. Deploy/demo if ready

### Incremental Delivery

1. Setup + Foundational → Grading engine ready
2. Add User Story 1 → Quiz-taking flow complete (MVP!)
3. Add User Story 2 → Attempt history queryable
4. Add User Story 3 → All question types verified
5. Polish → Edge cases, coverage, verification

### Summary

| Phase | Tasks | Parallel Tasks |
|-------|-------|----------------|
| Phase 1: Setup | T001–T005 | T001, T002 |
| Phase 2: Foundational | T006–T011 | T006, T007, T008 |
| Phase 3: US1 (P1) MVP | T012–T019 | T012, T013, T014 |
| Phase 4: US2 (P2) | T020–T022 | T020, T021 |
| Phase 5: US3 (P3) | T023–T025 | T023 |
| Phase 6: Polish | T026–T030 | T026, T027 |
| **Total** | **30 tasks** | **14 parallelizable** |

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- TDD is NON-NEGOTIABLE: RED → GREEN → REFACTOR for every task
- Zero LLM calls — all grading is deterministic exact-match
- Existing Quiz model at `backend/src/models/quiz.py` is enhanced (not recreated)
- Base model provides id, created_at, updated_at automatically
- User ID comes from X-User-ID header (auth handled externally)
- 80% minimum test coverage gate must pass before feature is complete
