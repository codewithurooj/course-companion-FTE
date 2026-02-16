# Tasks: Progress Tracking System

**Input**: Design documents from `/specs/005-progress-tracking/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/openapi.yaml, quickstart.md
**Branch**: `005-progress-tracking`

**Tests**: Included per TDD NON-NEGOTIABLE policy (CLAUDE.md). Red-Green-Refactor cycle enforced.

**Organization**: Tasks grouped by user story for independent implementation and testing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Web app**: `backend/src/`, `backend/tests/`
- All paths relative to repository root

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create project structure and shared models/schemas needed by all user stories

- [x] T001 Create ProgressStatus enum and Progress model in `backend/src/models/progress.py` per data-model.md (fields: id, user_id, chapter_id, status, started_at, completed_at, last_accessed, created_at, updated_at; UniqueConstraint on user_id+chapter_id; indexes on user_id, chapter_id, composite user_id+chapter_id)
- [x] T002 [P] Create Streak model in `backend/src/models/streak.py` per data-model.md (fields: id, user_id, current_streak, longest_streak, last_activity_date, created_at, updated_at; unique user_id; FK to users)
- [x] T003 [P] Create AchievementConditionType enum, Achievement model (string PK), and UserAchievement model in `backend/src/models/achievement.py` per data-model.md (Achievement: id slug, name, description, icon, condition_type, condition_threshold; UserAchievement: id, user_id, achievement_id, earned_at; UniqueConstraint on user_id+achievement_id)
- [x] T004 Register Progress, Streak, Achievement, UserAchievement, ProgressStatus, and AchievementConditionType in `backend/src/models/__init__.py` following existing pattern
- [x] T005 Create all Pydantic request/response schemas in `backend/src/schemas/progress.py` per data-model.md schemas section (ProgressUpdateRequest, ProgressUpdateResponse, CourseProgressSummary, OverallProgressResponse, ChapterProgressItem, CourseProgressResponse, StreakResponse, QuizHistoryItem, QuizHistoryResponse, AchievementResponse, AchievementsResponse)
- [x] T006 Register progress schemas in `backend/src/schemas/__init__.py` following existing pattern
- [x] T007 Create Alembic migration for progress table in `backend/alembic/versions/` — create progressstatus enum and progress table with indexes and constraints per data-model.md migration section
- [x] T008 [P] Create Alembic migration for streaks table in `backend/alembic/versions/` per data-model.md migration section
- [x] T009 [P] Create Alembic migration for achievements and user_achievements tables in `backend/alembic/versions/` — create achievementconditiontype enum, achievements table, user_achievements table with indexes and constraints per data-model.md migration section
- [x] T010 Seed predefined achievements data (8 achievements from data-model.md SEED_ACHIEVEMENTS) in the achievements migration or a separate data migration

**Checkpoint**: All models, schemas, and database tables ready. User story implementation can begin.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared test fixtures and service infrastructure that ALL user stories depend on

**CRITICAL**: No user story work can begin until this phase is complete

- [x] T011 Add progress test fixtures to `backend/tests/conftest.py` — factory functions for creating Progress, Streak, Achievement, and UserAchievement records; mock user/chapter/course/quiz data for testing
- [x] T012 Create empty service files with docstrings: `backend/src/services/progress_service.py`, `backend/src/services/streak_service.py`, `backend/src/services/achievement_service.py`
- [x] T013 Create empty API route file `backend/src/api/progress.py` with FastAPI APIRouter and register it in `backend/src/api/router.py` (add `from src.api.progress import router as progress_router` and `api_router.include_router(progress_router, tags=["Progress"])`)
- [x] T014 Write contract tests for all 6 endpoints in `backend/tests/contract/test_progress_contract.py` — validate request/response schema shapes against contracts/openapi.yaml: OverallProgressResponse, CourseProgressResponse, ProgressUpdateRequest/Response, StreakResponse, QuizHistoryResponse, AchievementsResponse

**Checkpoint**: Foundation ready — user story implementation can now begin

---

## Phase 3: User Story 3 — Update Chapter Completion Status (Priority: P1) MVP

**Goal**: Enable recording chapter progress (the write operation all other stories depend on)

**Independent Test**: Update a chapter status and verify the change persists and is reflected in queries

**Why first**: US3 is the core write operation (PUT endpoint). US1 and US2 are read operations that depend on progress data existing. Implementing the write first means US1/US2 tests can create real data.

### Tests for US3

> **Write these FIRST, ensure they FAIL before implementation**

- [x] T015 [P] [US3] Write unit tests for progress upsert logic in `backend/tests/unit/test_progress_service.py` — test: create new progress (not_started→in_progress), complete chapter (in_progress→completed sets completed_at), regress status (completed→in_progress allowed per FR-010), update last_accessed on every change (FR-011), preserve first completed_at on re-completion, reject non-existent chapter_id (FR-009)
- [x] T016 [P] [US3] Write integration tests for PUT /users/{user_id}/progress/{chapter_id} in `backend/tests/integration/test_progress_api.py` — test: start chapter returns 200 with status "in_progress" and started_at timestamp, complete chapter returns 200 with completed_at, non-existent chapter returns 404 "chapter_not_found", regress completed→in_progress returns 200, invalid status returns 422, newly_awarded_achievements included in response

### Implementation for US3

- [x] T017 [US3] Implement `upsert_progress(session, user_id, chapter_id, status)` in `backend/src/services/progress_service.py` — use PostgreSQL UPSERT pattern from research.md (INSERT ON CONFLICT DO UPDATE); handle started_at (set on first non-not_started transition), completed_at (set on first completion, preserved on re-completion per edge case), last_accessed (always updated per FR-011); validate chapter_id exists (FR-009); return updated Progress record
- [x] T018 [US3] Implement PUT /users/{user_id}/progress/{chapter_id} endpoint in `backend/src/api/progress.py` — accept ProgressUpdateRequest body, call upsert_progress service, return ProgressUpdateResponse with newly_awarded_achievements (empty list for now, wired in US6); return 404 for non-existent chapter (FR-009), 422 for invalid request

**Checkpoint**: Chapter progress can be created and updated. Run `pytest tests/ -k "US3 or progress_service or update_chapter" -v`

---

## Phase 4: User Story 1 — View Overall Learning Progress (Priority: P1)

**Goal**: Users see their complete progress summary across all courses

**Independent Test**: Create varied progress across multiple courses, verify summary aggregates correctly

### Tests for US1

> **Write these FIRST, ensure they FAIL before implementation**

- [x] T019 [P] [US1] Write unit tests for overall progress aggregation in `backend/tests/unit/test_progress_service.py` — test: user with progress across 3 courses returns correct totals, user with zero progress returns zeros and empty courses list, user with 100% completion returns correct percentages, completion_percentage rounded to one decimal place (FR-007), only published courses included
- [x] T020 [P] [US1] Write integration tests for GET /users/{user_id}/progress in `backend/tests/integration/test_progress_api.py` — test: returns 200 with OverallProgressResponse shape, multi-course aggregation correct, zero-progress user returns zeros, non-existent user returns 404

### Implementation for US1

- [x] T021 [US1] Implement `get_overall_progress(session, user_id)` in `backend/src/services/progress_service.py` — use DB-level aggregation query from research.md (JOIN courses→chapters→progress, GROUP BY course, COUNT + FILTER for completed/in_progress); calculate completion_percentage = round(completed/total * 100, 1) per FR-007; return OverallProgressResponse
- [x] T022 [US1] Implement GET /users/{user_id}/progress endpoint in `backend/src/api/progress.py` — call get_overall_progress service, return OverallProgressResponse; return 404 for non-existent user

**Checkpoint**: Overall progress summary works. Run `pytest tests/ -k "US1 or overall_progress" -v`

---

## Phase 5: User Story 2 — Track Course-Specific Progress (Priority: P1)

**Goal**: Users see chapter-by-chapter progress within a specific course

**Independent Test**: Create progress records for one course, verify endpoint returns accurate per-chapter status

### Tests for US2

> **Write these FIRST, ensure they FAIL before implementation**

- [x] T023 [P] [US2] Write unit tests for course-specific progress in `backend/tests/unit/test_progress_service.py` — test: 5 of 10 chapters completed returns 50% with correct per-chapter status, course not started returns all "not_started" with 0%, mixed status chapters (completed/in_progress/not_started) all represented, chapters ordered by chapter.order, non-existent course returns error
- [x] T024 [P] [US2] Write integration tests for GET /users/{user_id}/progress/{course_id} in `backend/tests/integration/test_progress_api.py` — test: returns 200 with CourseProgressResponse shape, chapter statuses correct, zero-progress course returns all not_started, non-existent course returns 404 "course_not_found", non-existent user returns 404

### Implementation for US2

- [x] T025 [US2] Implement `get_course_progress(session, user_id, course_id)` in `backend/src/services/progress_service.py` — use course-specific query from research.md (LEFT JOIN chapters→progress, COALESCE status to 'not_started', ORDER BY chapter.order); validate course_id exists; calculate completion_percentage; return CourseProgressResponse
- [x] T026 [US2] Implement GET /users/{user_id}/progress/{course_id} endpoint in `backend/src/api/progress.py` — call get_course_progress service, return CourseProgressResponse; return 404 for non-existent user or course

**Checkpoint**: Course-specific progress works. Run `pytest tests/ -k "US2 or course_progress" -v`

---

## Phase 6: User Story 4 — Track Learning Streaks (Priority: P2)

**Goal**: Users see their consecutive-day learning streak and all-time best

**Independent Test**: Simulate activity over multiple days, verify streak calculation logic

### Tests for US4

> **Write these FIRST, ensure they FAIL before implementation**

- [x] T027 [P] [US4] Write unit tests for streak update logic in `backend/tests/unit/test_streak_service.py` — test: same-day activity no change, consecutive day increments streak, gap day resets to 1 (FR-015), longest_streak preserved when current resets, first-ever activity initializes to 1, multiple same-day calls idempotent, streak across UTC day boundary correct
- [x] T028 [P] [US4] Write integration tests for GET /users/{user_id}/streak in `backend/tests/integration/test_progress_api.py` — test: returns 200 with StreakResponse shape, active streak returns correct current and longest, no activity returns zeros with null last_activity_date, non-existent user returns 404

### Implementation for US4

- [x] T029 [US4] Implement `update_streak(streak, today)` pure function and `get_or_create_streak(session, user_id)` in `backend/src/services/streak_service.py` — implement streak update algorithm from research.md (compare last_activity_date with today UTC date; same day=no-op, yesterday=increment, older=reset to 1; update longest_streak); get_or_create upserts streak record
- [x] T030 [US4] Implement GET /users/{user_id}/streak endpoint in `backend/src/api/progress.py` — call get_or_create_streak, return StreakResponse; return 404 for non-existent user
- [x] T031 [US4] Wire streak update into PUT /users/{user_id}/progress/{chapter_id} endpoint — after upsert_progress, call update_streak to record daily activity (FR-014)

**Checkpoint**: Streak tracking works. Run `pytest tests/ -k "US4 or streak" -v`

---

## Phase 7: User Story 5 — View Quiz Performance History (Priority: P2)

**Goal**: Users review their quiz attempts with scores, dates, and pass/fail status

**Independent Test**: Create quiz attempt records, verify history endpoint returns accurate chronological results

### Tests for US5

> **Write these FIRST, ensure they FAIL before implementation**

- [x] T032 [P] [US5] Write unit tests for quiz history retrieval in `backend/tests/unit/test_progress_service.py` — test: 3 attempts returns all with scores/dates/passed, empty history returns empty list, course_id filter returns only matching course quizzes, results in reverse chronological order (FR-018), pagination with limit/offset works
- [x] T033 [P] [US5] Write integration tests for GET /users/{user_id}/quiz-history in `backend/tests/integration/test_progress_api.py` — test: returns 200 with QuizHistoryResponse shape, multiple attempts returned correctly, course_id query param filters results, empty history returns total_attempts=0, non-existent user returns 404

### Implementation for US5

- [x] T034 [US5] Implement `get_quiz_history(session, user_id, course_id=None, limit=50, offset=0)` in `backend/src/services/progress_service.py` — query existing quiz_attempts table (AD-003) with JOINs to quizzes and chapters per research.md query pattern; optional course_id filter; ORDER BY created_at DESC (FR-018); LIMIT/OFFSET pagination; return QuizHistoryResponse
- [x] T035 [US5] Implement GET /users/{user_id}/quiz-history endpoint in `backend/src/api/progress.py` — accept optional query params course_id (UUID), limit (int, 1-100, default 50), offset (int, >=0, default 0); call get_quiz_history service; return QuizHistoryResponse; return 404 for non-existent user

**Checkpoint**: Quiz history works. Run `pytest tests/ -k "US5 or quiz_history" -v`

---

## Phase 8: User Story 6 — Earn and View Achievements (Priority: P3)

**Goal**: Users earn badges for milestones and can view all earned/available achievements

**Independent Test**: Trigger achievement conditions, verify awarding and visibility

### Tests for US6

> **Write these FIRST, ensure they FAIL before implementation**

- [x] T036 [P] [US6] Write unit tests for achievement evaluation in `backend/tests/unit/test_achievement_service.py` — test: first chapter completion awards "first_steps", 10 chapters awards "bookworm", all chapters in course awards "course_complete", streak=3 awards "streak_3", streak=7 awards "streak_7", quiz passed awards "quiz_whiz", perfect score awards "perfectionist", no duplicate awards (FR-022), already-earned achievement not re-awarded
- [x] T037 [P] [US6] Write integration tests for GET /users/{user_id}/achievements in `backend/tests/integration/test_progress_api.py` — test: returns 200 with AchievementsResponse shape, earned achievements have earned=true with earned_at, unearned achievements have earned=false with earned_at=null, earned_count and total_available correct, non-existent user returns 404
- [x] T038 [P] [US6] Write integration test for achievement awarding via PUT progress endpoint — complete first chapter and verify "first_steps" appears in newly_awarded_achievements response field

### Implementation for US6

- [x] T039 [US6] Implement `check_and_award_achievements(session, user_id, trigger_context)` in `backend/src/services/achievement_service.py` — get unearned achievements for user; for each, evaluate condition_type against current state: first_chapter_completed (count completed chapters >= threshold), course_completed (all chapters in any course completed), streak_milestone (current_streak >= threshold), quiz_passed (count passed quizzes >= threshold), perfect_score (any quiz with score=100); award by inserting UserAchievement (FR-020); return list of newly awarded AchievementResponse
- [x] T040 [US6] Implement `get_user_achievements(session, user_id)` in `backend/src/services/achievement_service.py` — fetch all achievements LEFT JOIN user_achievements for user; return earned (with earned_at) and unearned (earned=false, earned_at=null) per FR-019; return AchievementsResponse
- [x] T041 [US6] Implement GET /users/{user_id}/achievements endpoint in `backend/src/api/progress.py` — call get_user_achievements, return AchievementsResponse; return 404 for non-existent user
- [x] T042 [US6] Wire achievement evaluation into PUT /users/{user_id}/progress/{chapter_id} endpoint — after upsert_progress and update_streak, call check_and_award_achievements with trigger context; include newly awarded achievements in ProgressUpdateResponse (SC-006: same request)

**Checkpoint**: Achievements work end-to-end. Run `pytest tests/ -k "US6 or achievement" -v`

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Validate all stories work together, edge cases, coverage gate

- [x] T043 Write edge case tests in `backend/tests/integration/test_progress_api.py` — test: concurrent progress updates (last-write-wins), progress for deleted/orphaned course, multiple chapter completions preserve first completed_at, UTC timezone boundary for streaks
- [x] T044 [P] Validate all contract tests pass against openapi.yaml in `backend/tests/contract/test_progress_contract.py` — ensure all 6 endpoints match schema
- [x] T045 Run full test suite with coverage: `pytest backend/tests/ --cov=src --cov-report=html` — verify minimum 80% coverage for all new files (models/progress.py, models/streak.py, models/achievement.py, schemas/progress.py, services/progress_service.py, services/streak_service.py, services/achievement_service.py, api/progress.py)
- [x] T046 Run quickstart.md validation — verify all 6 endpoints respond correctly with sample data per quickstart.md test commands

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Phase 1 completion — BLOCKS all user stories
- **US3 (Phase 3)**: Depends on Phase 2 — MUST complete before US1, US2, US4, US5, US6 (core write operation)
- **US1 (Phase 4)**: Depends on US3 (needs progress data to aggregate)
- **US2 (Phase 5)**: Depends on US3 (needs progress data to display) — can parallel with US1
- **US4 (Phase 6)**: Depends on US3 (streak wired into progress update)
- **US5 (Phase 7)**: Depends on Phase 2 only (reads existing quiz_attempts table) — can parallel with US1/US2/US4
- **US6 (Phase 8)**: Depends on US3 + US4 (achievements evaluate progress and streaks)
- **Polish (Phase 9)**: Depends on all user stories complete

### User Story Dependencies

```
Phase 1: Setup
    ↓
Phase 2: Foundational
    ↓
Phase 3: US3 (Write operation — MVP core)
    ↓         ↓           ↓            ↓
Phase 4:   Phase 5:    Phase 6:     Phase 7:
US1 (Read) US2 (Read)  US4 (Streak) US5 (Quiz History)
    ↓         ↓           ↓            ↓
         Phase 8: US6 (Achievements — depends on US3 + US4)
                        ↓
              Phase 9: Polish
```

### Within Each User Story

1. Tests MUST be written and FAIL before implementation (TDD)
2. Models before services
3. Services before endpoints
4. Core implementation before integration wiring
5. Story complete before moving to next priority

### Parallel Opportunities

- **Phase 1**: T002 + T003 can parallel (different model files); T007 + T008 + T009 can parallel (different migration files)
- **Phase 2**: T011 is blocking; T012 + T013 can parallel after T011
- **Phase 3**: T015 + T016 can parallel (unit vs integration tests); T017 before T018
- **Phase 4**: T019 + T020 can parallel; T21 before T022
- **Phase 5**: T023 + T024 can parallel; T025 before T026
- **Phase 6**: T027 + T028 can parallel; T029 → T030 → T031 sequential
- **Phase 7**: T032 + T033 can parallel; T034 before T035
- **Phase 8**: T036 + T037 + T038 can parallel; T039 → T040 → T041 → T042 sequential
- **US1 + US2 + US5 can run in parallel** after US3 completes (different endpoints, different test files)

---

## Parallel Example: After US3 Completes

```bash
# These three user stories can be implemented in parallel:

# Developer A: User Story 1 (Overall Progress)
Task T019: Unit tests for overall progress aggregation
Task T020: Integration tests for GET /users/{user_id}/progress
Task T021: Implement get_overall_progress service
Task T022: Implement GET overall progress endpoint

# Developer B: User Story 2 (Course Progress)
Task T023: Unit tests for course-specific progress
Task T024: Integration tests for GET /users/{user_id}/progress/{course_id}
Task T025: Implement get_course_progress service
Task T026: Implement GET course progress endpoint

# Developer C: User Story 5 (Quiz History)
Task T032: Unit tests for quiz history retrieval
Task T033: Integration tests for GET /users/{user_id}/quiz-history
Task T034: Implement get_quiz_history service
Task T035: Implement GET quiz history endpoint
```

---

## Implementation Strategy

### MVP First (US3 Only)

1. Complete Phase 1: Setup (models, schemas, migrations)
2. Complete Phase 2: Foundational (fixtures, empty services, route registration)
3. Complete Phase 3: US3 — Update Chapter Completion Status
4. **STOP and VALIDATE**: Chapter progress can be created/updated/queried
5. This is the minimum viable progress tracking

### Incremental Delivery

1. Setup + Foundational → Infrastructure ready
2. **US3** → Core write operation → Progress recording works (MVP!)
3. **US1 + US2** → Read operations → Users can view their progress
4. **US4** → Streak tracking → Gamification begins
5. **US5** → Quiz history → Learning insights available
6. **US6** → Achievements → Full gamification suite
7. Polish → Edge cases, coverage, validation

### Coverage Target

All new files must meet 80% minimum coverage:
- `backend/src/models/progress.py`
- `backend/src/models/streak.py`
- `backend/src/models/achievement.py`
- `backend/src/schemas/progress.py`
- `backend/src/services/progress_service.py`
- `backend/src/services/streak_service.py`
- `backend/src/services/achievement_service.py`
- `backend/src/api/progress.py`

---

## Notes

- [P] tasks = different files, no dependencies between them
- [Story] label maps task to specific user story for traceability
- US3 before US1/US2 because write operation must exist before read operations can be tested with real data
- US5 (Quiz History) has no dependency on US3 — it reads existing quiz_attempts from Feature 004
- US6 (Achievements) depends on both progress (US3) and streaks (US4) for evaluation
- All timestamps UTC per FR-004
- Zero LLM calls in all endpoints per FR-023
- Achievement awarding inline per SC-006 (same request)
