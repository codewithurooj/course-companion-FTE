# Tasks: Chapter Navigation System

**Input**: Design documents from `/specs/003-chapter-navigation/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/openapi.yaml, quickstart.md
**Branch**: `003-chapter-navigation`

**Tests**: TDD is NON-NEGOTIABLE per CLAUDE.md. Tests are written FIRST (Red), then implementation (Green), then refactor.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4)
- Include exact file paths in descriptions

## Path Conventions

- **Web app**: `backend/src/`, `backend/tests/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create navigation feature scaffolding and shared components needed by all user stories

- [x] T001 Create navigation schema file with ChapterMetadata, `compute_is_locked` helper, and error codes in `backend/src/schemas/navigation.py`
- [x] T002 Create UserPosition model with compound key (user_id, course_id) in `backend/src/models/user_position.py`
- [x] T003 Register UserPosition in models package `backend/src/models/__init__.py`
- [x] T004 Generate Alembic migration for `user_positions` table with indexes in `backend/alembic/versions/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Navigation service core and API route registration — MUST complete before any user story endpoint

**CRITICAL**: No user story work can begin until this phase is complete

- [x] T005 Create NavigationService class skeleton with constructor (accepts AsyncSession) in `backend/src/services/navigation_service.py`
- [x] T006 Create navigation API router skeleton with `get_user_tier` dependency in `backend/src/api/navigation.py`
- [x] T007 Register navigation router in `backend/src/api/router.py`
- [x] T008 Register navigation schemas in `backend/src/schemas/__init__.py`

**Checkpoint**: Foundation ready — user story implementation can now begin

---

## Phase 3: User Story 1 — Navigate to Next Chapter (Priority: P1) MVP

**Goal**: `GET /api/v1/chapters/{chapter_id}/next` returns metadata for the next chapter in sequence based on `order` field, or null when at last chapter. Includes `is_locked` based on premium status and user tier.

**Independent Test**: Request next chapter endpoint with known chapter_id → verify correct next chapter metadata returned with is_locked computed from tier + is_premium.

**Spec Ref**: FR-001, FR-005, FR-006, FR-007, FR-009, FR-010, FR-011

### Tests for User Story 1

> **Write these tests FIRST, ensure they FAIL before implementation**

- [x] T009 [P] [US1] Contract test: validate `NextChapterResponse` schema (chapter field with id/title/order/is_locked, message field) in `backend/tests/contract/test_navigation_contract.py`
- [x] T010 [P] [US1] Unit test: `NavigationService.get_next_chapter()` returns next chapter by order, returns null for last chapter, raises ValueError for invalid chapter_id in `backend/tests/unit/test_navigation_service.py`
- [x] T011 [P] [US1] Integration test: `GET /chapters/{id}/next` returns 200 with next chapter metadata, returns null chapter at end, returns 404 for invalid UUID in `backend/tests/integration/test_navigation_api.py`

### Implementation for User Story 1

- [x] T012 [US1] Add `NextChapterResponse` schema to `backend/src/schemas/navigation.py` (chapter: ChapterMetadata | None, message: str | None)
- [x] T013 [US1] Implement `NavigationService.get_next_chapter(chapter_id, user_tier)` using ORDER BY order ASC LIMIT 1 query in `backend/src/services/navigation_service.py`
- [x] T014 [US1] Implement `GET /api/v1/chapters/{chapter_id}/next` endpoint with 404 handling in `backend/src/api/navigation.py`
- [x] T015 [US1] Verify all US1 tests pass (Green) and refactor if needed

**Checkpoint**: Next chapter navigation fully functional and testable independently

---

## Phase 4: User Story 2 — Navigate to Previous Chapter (Priority: P1)

**Goal**: `GET /api/v1/chapters/{chapter_id}/previous` returns metadata for the previous chapter in sequence based on `order` field, or null when at first chapter. Includes `is_locked` based on premium status and user tier.

**Independent Test**: Request previous chapter endpoint with known chapter_id → verify correct previous chapter metadata returned.

**Spec Ref**: FR-002, FR-005, FR-006, FR-007, FR-009, FR-010, FR-011

### Tests for User Story 2

> **Write these tests FIRST, ensure they FAIL before implementation**

- [x] T016 [P] [US2] Contract test: validate `PreviousChapterResponse` schema in `backend/tests/contract/test_navigation_contract.py`
- [x] T017 [P] [US2] Unit test: `NavigationService.get_previous_chapter()` returns previous chapter by order DESC, returns null for first chapter, raises ValueError for invalid chapter_id in `backend/tests/unit/test_navigation_service.py`
- [x] T018 [P] [US2] Integration test: `GET /chapters/{id}/previous` returns 200 with previous chapter, returns null at start, returns 404 for invalid UUID in `backend/tests/integration/test_navigation_api.py`

### Implementation for User Story 2

- [x] T019 [US2] Add `PreviousChapterResponse` schema to `backend/src/schemas/navigation.py`
- [x] T020 [US2] Implement `NavigationService.get_previous_chapter(chapter_id, user_tier)` using ORDER BY order DESC LIMIT 1 query in `backend/src/services/navigation_service.py`
- [x] T021 [US2] Implement `GET /api/v1/chapters/{chapter_id}/previous` endpoint with 404 handling in `backend/src/api/navigation.py`
- [x] T022 [US2] Verify all US2 tests pass (Green) and refactor if needed

**Checkpoint**: Next + Previous chapter navigation both fully functional

---

## Phase 5: User Story 3 — View Course Table of Contents (Priority: P1)

**Goal**: `GET /api/v1/courses/{course_id}/toc` returns flat list of all chapters with id, title, order, is_locked. When authenticated (X-User-Id header), includes `is_completed` and `completed_count`. Unauthenticated users see lock status but no completion info.

**Independent Test**: Request TOC for a course → verify all chapters listed in order with correct is_locked. Verify authenticated request includes is_completed. Verify unauthenticated omits completion.

**Spec Ref**: FR-003, FR-005, FR-006, FR-007, FR-008, FR-010, FR-011

### Tests for User Story 3

> **Write these tests FIRST, ensure they FAIL before implementation**

- [x] T023 [P] [US3] Contract test: validate `TOCChapter` schema (is_completed omitted when None) and `TableOfContentsResponse` schema (completed_count omitted when None) in `backend/tests/contract/test_navigation_contract.py`
- [x] T024 [P] [US3] Unit test: `NavigationService.get_toc()` returns all chapters ordered, computes is_locked per chapter, omits completion for unauthenticated in `backend/tests/unit/test_navigation_service.py`
- [x] T025 [P] [US3] Integration test: `GET /courses/{id}/toc` returns 200 with full chapter list, shows is_locked correctly, returns 404 for invalid course_id in `backend/tests/integration/test_navigation_api.py`

### Implementation for User Story 3

- [x] T026 [US3] Add `TOCChapter` and `TableOfContentsResponse` schemas with `model_serializer` to omit None completion fields in `backend/src/schemas/navigation.py`
- [x] T027 [US3] Implement `NavigationService.get_toc(course_id, user_tier, user_id)` with batch chapter fetch and lock computation in `backend/src/services/navigation_service.py`
- [x] T028 [US3] Implement `GET /api/v1/courses/{course_id}/toc` endpoint with X-User-Id and X-User-Tier header extraction in `backend/src/api/navigation.py`
- [x] T029 [US3] Verify all US3 tests pass (Green) and refactor if needed

**Checkpoint**: TOC + Next + Previous all functional — Phase 1 deterministic navigation complete for courses

---

## Phase 6: User Story 4 — Resume Learning Position (Priority: P2)

**Goal**: `GET /api/v1/users/{user_id}/current-chapter` returns the user's current chapter position for a specific course (or most recently accessed). New users with no history get first chapter. Invalid user returns 404.

**Independent Test**: Request current chapter for a user with known position → verify correct chapter metadata and last_accessed timestamp. Request for new user → verify first chapter returned. Request for invalid user → verify 404.

**Spec Ref**: FR-004, FR-006, FR-007, FR-010, FR-011

### Tests for User Story 4

> **Write these tests FIRST, ensure they FAIL before implementation**

- [x] T030 [P] [US4] Contract test: validate `CurrentChapterResponse` schema (course_id, course_title, current_chapter, last_accessed) in `backend/tests/contract/test_navigation_contract.py`
- [x] T031 [P] [US4] Unit test: `NavigationService.get_current_chapter()` returns correct position, returns first chapter for new user, raises ValueError for invalid user_id in `backend/tests/unit/test_navigation_service.py`
- [x] T032 [P] [US4] Integration test: `GET /users/{id}/current-chapter` returns 200 with current position, handles new user fallback, returns 404 for invalid UUID in `backend/tests/integration/test_navigation_api.py`

### Implementation for User Story 4

- [x] T033 [US4] Add `CurrentChapterResponse` schema to `backend/src/schemas/navigation.py`
- [x] T034 [US4] Implement `NavigationService.get_current_chapter(user_id, course_id, user_tier)` with user_positions lookup and first-chapter fallback in `backend/src/services/navigation_service.py`
- [x] T035 [US4] Implement `GET /api/v1/users/{user_id}/current-chapter` endpoint with optional course_id query param in `backend/src/api/navigation.py`
- [x] T036 [US4] Verify all US4 tests pass (Green) and refactor if needed

**Checkpoint**: All 4 user stories functional — complete chapter navigation system

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Edge cases, lock computation accuracy, and coverage validation

- [x] T037 [P] Unit test: `compute_is_locked()` helper for all tier combinations (unauthenticated, free, premium, pro, team) in `backend/tests/unit/test_navigation_service.py`
- [x] T038 [P] Integration test: edge cases — single-chapter course, deleted chapter (SET NULL fallback), chapter reordering in `backend/tests/integration/test_navigation_api.py`
- [x] T039 [P] Unit test: UserPosition model constraints (unique user+course, FK cascade on chapter delete) in `backend/tests/unit/test_navigation_models.py`
- [x] T040 Run full test suite with coverage: `pytest --cov=src --cov-report=html` and verify >= 80% coverage on navigation modules
- [x] T041 Validate all endpoints against `specs/003-chapter-navigation/contracts/openapi.yaml` contract shapes
- [x] T042 Run quickstart.md validation — verify documented setup steps work end-to-end

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Phase 1 completion — BLOCKS all user stories
- **User Stories (Phases 3-6)**: All depend on Phase 2 completion
  - US1 (Phase 3): No inter-story dependencies
  - US2 (Phase 4): No inter-story dependencies (can run parallel with US1)
  - US3 (Phase 5): No inter-story dependencies (can run parallel with US1/US2)
  - US4 (Phase 6): Depends on UserPosition model from Phase 1 (already done by Phase 2)
- **Polish (Phase 7)**: Depends on all user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Start after Phase 2 — No dependencies on other stories
- **User Story 2 (P1)**: Start after Phase 2 — No dependencies on other stories. Shares service file with US1 but different methods
- **User Story 3 (P1)**: Start after Phase 2 — No dependencies on other stories. Shares service file but different method
- **User Story 4 (P2)**: Start after Phase 2 — Uses UserPosition model. Independent of US1/US2/US3

### Within Each User Story

1. Tests MUST be written and FAIL before implementation (Red)
2. Contract tests → Unit tests → Integration tests (test order)
3. Schemas before service methods (implementation order)
4. Service methods before API endpoints
5. All tests GREEN before moving to next story

### External Dependencies

- **002-content-management**: Provides `Chapter` model with `order`, `is_premium`, `course_id` fields — REQUIRED
- **001-foundational-infrastructure**: Provides `Base` model, database config, API router — REQUIRED
- **User model**: Provides `SubscriptionTier` enum and `User` entity — REQUIRED
- **AccessService**: Provides `PREMIUM_TIERS` pattern — REFERENCE ONLY (navigation has own `compute_is_locked`)

### Parallel Opportunities

Within each user story, all test tasks marked [P] can run in parallel:

```bash
# US1 Tests (parallel)
Task T009: Contract test for NextChapterResponse
Task T010: Unit test for get_next_chapter()
Task T011: Integration test for GET /chapters/{id}/next

# US2 Tests (parallel)
Task T016: Contract test for PreviousChapterResponse
Task T017: Unit test for get_previous_chapter()
Task T018: Integration test for GET /chapters/{id}/previous
```

US1 and US2 can run in parallel since they touch different methods in the same service file.

---

## Implementation Strategy

### MVP First (User Story 1 + 2 Only)

1. Complete Phase 1: Setup (T001-T004)
2. Complete Phase 2: Foundational (T005-T008)
3. Complete Phase 3: User Story 1 — Next Chapter (T009-T015)
4. Complete Phase 4: User Story 2 — Previous Chapter (T016-T022)
5. **STOP and VALIDATE**: Test next/previous navigation independently
6. Deploy/demo if ready — basic sequential navigation works

### Incremental Delivery

1. Setup + Foundational → Foundation ready
2. Add US1 (Next) → Test → Deployable MVP with forward navigation
3. Add US2 (Previous) → Test → Full sequential navigation
4. Add US3 (TOC) → Test → Course overview available
5. Add US4 (Resume) → Test → Learning position tracking
6. Polish → Coverage validation → Production ready

### File Touch Map

| File | Tasks |
|------|-------|
| `backend/src/schemas/navigation.py` | T001, T012, T019, T026, T033 |
| `backend/src/models/user_position.py` | T002 |
| `backend/src/models/__init__.py` | T003 |
| `backend/src/services/navigation_service.py` | T005, T013, T020, T027, T034 |
| `backend/src/api/navigation.py` | T006, T014, T021, T028, T035 |
| `backend/src/api/router.py` | T007 |
| `backend/src/schemas/__init__.py` | T008 |
| `backend/tests/contract/test_navigation_contract.py` | T009, T016, T023, T030 |
| `backend/tests/unit/test_navigation_service.py` | T010, T017, T024, T031, T037 |
| `backend/tests/integration/test_navigation_api.py` | T011, T018, T025, T032, T038 |
| `backend/tests/unit/test_navigation_models.py` | T039 |

---

## Notes

- [P] tasks = different files, no dependencies on each other
- [Story] label maps task to specific user story for traceability
- Each user story is independently completable and testable
- TDD cycle: Red (write failing test) → Green (minimal implementation) → Refactor
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- `compute_is_locked()` in navigation schemas is navigation-specific (does NOT replace AccessService from 002)
- UserPosition.current_chapter_id uses ON DELETE SET NULL for graceful handling of deleted chapters
- TOC serialization uses `model_serializer` to omit `is_completed` and `completed_count` for unauthenticated
- All navigation is deterministic — zero LLM calls (SC-007)
