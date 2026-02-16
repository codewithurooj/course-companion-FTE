# Tasks: Content Management System

**Input**: Design documents from `/specs/002-content-management/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/openapi.yaml, quickstart.md
**Feature Branch**: `002-content-management`
**Date**: 2026-02-05

**Tests**: Included per CLAUDE.md TDD mandate (NON-NEGOTIABLE). Tests are written FIRST following Red-Green-Refactor cycle.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Backend source**: `backend/src/`
- **Backend tests**: `backend/tests/`
- **Migrations**: `backend/alembic/versions/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Extend foundational infrastructure from 001 with content management models, schemas, and service scaffolding.

- [ ] T001 Create Course SQLAlchemy model with all fields (id, title, description, slug, thumbnail_url, is_published) and chapter relationship in `backend/src/models/course.py`
- [ ] T002 [P] Create Chapter SQLAlchemy model with all fields (id, course_id, title, content_path, order, estimated_minutes, is_premium, current_version) and unique constraint on (course_id, order) in `backend/src/models/chapter.py`
- [ ] T003 [P] Create ContentVersion SQLAlchemy model with all fields (id, chapter_id, version_number, content_path, content_hash, created_by) and unique constraint on (chapter_id, version_number) in `backend/src/models/content_version.py`
- [ ] T004 Register all models in `backend/src/models/__init__.py` (import Course, Chapter, ContentVersion)
- [ ] T005 Create Pydantic response schemas (CourseListItem, CourseDetail, CoursesListResponse, ChapterPreview, ChapterListItem, ChapterContent, ChapterListResponse, ContentVersionInfo, PaginationMeta) in `backend/src/schemas/course.py` and `backend/src/schemas/chapter.py`
- [ ] T006 [P] Create error response schemas (ErrorDetail, HTTPError) extending existing ErrorResponse in `backend/src/schemas/errors.py`
- [ ] T007 Create Alembic migration for courses table with thumbnail_url column, chapters table with content_path and current_version columns, and content_versions table in `backend/alembic/versions/`
- [ ] T008 Add CONTENT_STREAMING_THRESHOLD_KB setting to `backend/src/config.py` (default: 500)

**Checkpoint**: All models, schemas, and migrations ready. Database tables can be created.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core services that MUST be complete before ANY user story endpoint can be implemented.

**CRITICAL**: No user story work can begin until this phase is complete.

- [ ] T009 Implement ContentService for R2 content retrieval (get_content, stream_content, handle NoSuchKey/ServiceUnavailable errors) in `backend/src/services/content_service.py`
- [ ] T010 [P] Implement AccessService for premium content gating (check_chapter_access with SubscriptionTier enum, PREMIUM_TIERS set) in `backend/src/services/access_service.py`
- [ ] T011 Register courses and chapters routers in `backend/src/api/router.py` (create empty router files `backend/src/api/courses.py` and `backend/src/api/chapters.py` with router instances)

**Checkpoint**: Foundation ready - services and routing scaffolded, user story implementation can now begin.

---

## Phase 3: User Story 1 - Browse Available Courses (Priority: P1) MVP

**Goal**: Learners can see all available courses with metadata via `GET /courses` endpoint.

**Independent Test**: Request the courses list endpoint and verify it returns course metadata with pagination.

### Tests for User Story 1

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T012 [P] [US1] Contract test: verify CoursesListResponse schema matches OpenAPI contract (required fields: id, title, slug, chapter_count, total_duration_minutes, free_chapter_count, pagination) in `backend/tests/contract/test_courses_contract.py`
- [ ] T013 [P] [US1] Integration test: GET /courses returns 200 with list of courses and pagination metadata in `backend/tests/integration/test_courses_api.py`
- [ ] T014 [P] [US1] Integration test: GET /courses returns empty list with 200 when no courses exist in `backend/tests/integration/test_courses_api.py`
- [ ] T015 [P] [US1] Integration test: GET /courses shows both free and premium courses with is_published filter in `backend/tests/integration/test_courses_api.py`
- [ ] T016 [P] [US1] Unit test: CourseService.list_courses returns paginated results with correct offset/limit in `backend/tests/unit/test_course_service.py`

### Implementation for User Story 1

- [ ] T017 [US1] Implement CourseService.list_courses (async query with pagination, published filter, eager load chapter counts) in `backend/src/services/course_service.py`
- [ ] T018 [US1] Implement GET /courses endpoint with offset/limit query params, calls CourseService, returns CoursesListResponse in `backend/src/api/courses.py`
- [ ] T019 [US1] Wire GET /courses endpoint into router and verify all US1 tests pass

**Checkpoint**: GET /courses endpoint fully functional. Learners can browse the course catalog.

---

## Phase 4: User Story 2 - View Course Details (Priority: P1)

**Goal**: Learners can view detailed information about a specific course including chapter previews via `GET /courses/{course_id}`.

**Independent Test**: Request a specific course's metadata and verify all details including chapter previews are returned.

### Tests for User Story 2

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T020 [P] [US2] Contract test: verify CourseDetail schema matches OpenAPI contract (extends CourseListItem with is_published, created_at, updated_at, chapters array of ChapterPreview) in `backend/tests/contract/test_courses_contract.py`
- [ ] T021 [P] [US2] Integration test: GET /courses/{course_id} returns 200 with complete course metadata and chapter previews in `backend/tests/integration/test_courses_api.py`
- [ ] T022 [P] [US2] Integration test: GET /courses/{course_id} returns 404 with ErrorDetail for invalid course ID in `backend/tests/integration/test_courses_api.py`
- [ ] T023 [P] [US2] Integration test: GET /courses/{course_id} shows which chapters are free vs premium in chapter previews in `backend/tests/integration/test_courses_api.py`

### Implementation for User Story 2

- [ ] T024 [US2] Implement CourseService.get_course_by_id (async query with eager-loaded chapters ordered by chapter.order) in `backend/src/services/course_service.py`
- [ ] T025 [US2] Implement GET /courses/{course_id} endpoint with UUID path param, 404 handling, returns CourseDetail in `backend/src/api/courses.py`
- [ ] T026 [US2] Verify all US2 tests pass and US1 tests remain green

**Checkpoint**: GET /courses/{course_id} endpoint fully functional. Learners can view course details with chapter previews.

---

## Phase 5: User Story 3 - Read Chapter Content (Priority: P1)

**Goal**: Learners can read a specific chapter's content served verbatim from R2 via `GET /chapters/{chapter_id}`.

**Independent Test**: Request a chapter endpoint and verify the exact content stored in R2 is returned with 100% fidelity.

### Tests for User Story 3

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T027 [P] [US3] Contract test: verify ChapterContent schema matches OpenAPI contract (required: id, title, content, content_type, order, estimated_minutes, is_premium, version) in `backend/tests/contract/test_chapters_contract.py`
- [ ] T028 [P] [US3] Integration test: GET /chapters/{chapter_id} returns 200 with full content exactly as stored (markdown with code blocks preserved) in `backend/tests/integration/test_chapters_api.py`
- [ ] T029 [P] [US3] Integration test: GET /chapters/{chapter_id} returns 404 for invalid chapter ID in `backend/tests/integration/test_chapters_api.py`
- [ ] T030 [P] [US3] Integration test: GET /chapters/{chapter_id} returns 403 with premium_required error for premium chapter accessed by free user in `backend/tests/integration/test_chapters_api.py`
- [ ] T031 [P] [US3] Integration test: GET /chapters/{chapter_id} preserves code snippets with language tags intact in `backend/tests/integration/test_chapters_api.py`
- [ ] T032 [P] [US3] Unit test: ContentService.get_content returns raw bytes from R2 without modification in `backend/tests/unit/test_content_service.py`
- [ ] T033 [P] [US3] Unit test: AccessService.check_chapter_access grants free content to all tiers and blocks premium content for free tier in `backend/tests/unit/test_access_service.py`

### Implementation for User Story 3

- [ ] T034 [US3] Implement ChapterService.get_chapter_by_id (async query by UUID) in `backend/src/services/chapter_service.py`
- [ ] T035 [US3] Implement GET /chapters/{chapter_id} endpoint with premium gating (call AccessService before R2 fetch), R2 content retrieval via ContentService, return ChapterContent response in `backend/src/api/chapters.py`
- [ ] T036 [US3] Handle R2 503 errors: return 503 with Retry-After header and service_unavailable ErrorDetail in `backend/src/api/chapters.py`
- [ ] T037 [US3] Verify all US3 tests pass and US1/US2 tests remain green

**Checkpoint**: GET /chapters/{chapter_id} endpoint fully functional. Learners can read chapter content with premium gating enforced.

---

## Phase 6: User Story 4 - Navigate Course Chapters (Priority: P2)

**Goal**: Learners can see all chapters in a course in order via `GET /courses/{course_id}/chapters`.

**Independent Test**: Request the chapter list for a course and verify correct ordering and metadata.

### Tests for User Story 4

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T038 [P] [US4] Contract test: verify ChapterListResponse schema matches OpenAPI contract (required: course_id, course_title, chapters array of ChapterListItem with current_version) in `backend/tests/contract/test_chapters_contract.py`
- [ ] T039 [P] [US4] Integration test: GET /courses/{course_id}/chapters returns 200 with chapters ordered by order field in `backend/tests/integration/test_chapters_api.py`
- [ ] T040 [P] [US4] Integration test: GET /courses/{course_id}/chapters shows premium status on each chapter in `backend/tests/integration/test_chapters_api.py`
- [ ] T041 [P] [US4] Integration test: GET /courses/{course_id}/chapters returns 404 for non-existent course ID in `backend/tests/integration/test_chapters_api.py`

### Implementation for User Story 4

- [ ] T042 [US4] Implement ChapterService.list_chapters_by_course (async query ordered by chapter.order, verify course exists first) in `backend/src/services/chapter_service.py`
- [ ] T043 [US4] Implement GET /courses/{course_id}/chapters endpoint with 404 handling, returns ChapterListResponse in `backend/src/api/chapters.py`
- [ ] T044 [US4] Verify all US4 tests pass and US1/US2/US3 tests remain green

**Checkpoint**: GET /courses/{course_id}/chapters endpoint fully functional. Learners can navigate course structure.

---

## Phase 7: User Story 5 - Access Versioned Content (Priority: P3)

**Goal**: Administrators and learners can retrieve specific content versions via `GET /chapters/{chapter_id}?version={n}`.

**Independent Test**: Retrieve content with version parameter and verify the correct version is returned.

### Tests for User Story 5

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T045 [P] [US5] Integration test: GET /chapters/{chapter_id} without version param returns latest version (current_version from chapter) in `backend/tests/integration/test_chapters_api.py`
- [ ] T046 [P] [US5] Integration test: GET /chapters/{chapter_id}?version=1 returns specific version content from content_versions table in `backend/tests/integration/test_chapters_api.py`
- [ ] T047 [P] [US5] Integration test: GET /chapters/{chapter_id}?version=999 returns 404 for non-existent version in `backend/tests/integration/test_chapters_api.py`
- [ ] T048 [P] [US5] Unit test: ContentService resolves version to correct R2 content_path via ContentVersion lookup in `backend/tests/unit/test_content_service.py`

### Implementation for User Story 5

- [ ] T049 [US5] Implement ChapterService.get_content_version (query content_versions table by chapter_id and version_number) in `backend/src/services/chapter_service.py`
- [ ] T050 [US5] Update GET /chapters/{chapter_id} endpoint to accept optional `version` query param; if provided, resolve content_path from ContentVersion; if not found return 404 version_not_found error in `backend/src/api/chapters.py`
- [ ] T051 [US5] Verify all US5 tests pass and US1/US2/US3/US4 tests remain green

**Checkpoint**: Content versioning fully functional. Any stored version can be retrieved on demand.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories and final quality gates.

- [ ] T052 [P] Add streaming support for large content (>500KB) using FastAPI StreamingResponse with head_object size check in `backend/src/services/content_service.py`
- [ ] T053 [P] Add database indexes: partial index on courses.is_published, index on chapters.course_id (verify via migration) in `backend/alembic/versions/`
- [ ] T054 Run full test suite with coverage: `pytest --cov=src --cov-report=html` and verify >= 80% coverage
- [ ] T055 [P] Validate all endpoints against quickstart.md examples (manual or scripted smoke test)
- [ ] T056 Run quickstart.md validation: verify all documented curl examples work against running server

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Phase 1 models/schemas being complete - BLOCKS all user stories
- **User Stories (Phases 3-7)**: All depend on Phase 2 completion
  - US1, US2, US3 are all P1 and should be done sequentially (US1 first as MVP)
  - US4 (P2) depends on Phase 2 only, can parallel with US3 if desired
  - US5 (P3) depends on Phase 2 only, can parallel with US4 if desired
- **Polish (Phase 8)**: Depends on all user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Phase 2 - No dependencies on other stories
- **User Story 2 (P1)**: Can start after Phase 2 - Uses CourseService from US1 (extends it)
- **User Story 3 (P1)**: Can start after Phase 2 - Uses ContentService and AccessService from Phase 2
- **User Story 4 (P2)**: Can start after Phase 2 - Uses ChapterService (extends it from US3)
- **User Story 5 (P3)**: Can start after Phase 2 - Extends chapter endpoint from US3

### Within Each User Story

- Tests MUST be written and FAIL before implementation (Red phase)
- Models before services (already done in Phase 1)
- Services before endpoints
- Core implementation before integration
- All story tests green before moving to next priority (Green phase)

### Parallel Opportunities

- T002, T003 can run in parallel (different model files)
- T005, T006 can run in parallel (different schema files)
- All test tasks marked [P] within a story can run in parallel
- US4 and US5 can run in parallel once Phase 2 is complete (different endpoints/concerns)

---

## Parallel Example: User Story 3

```bash
# Launch all tests for US3 together (all [P] - different test files):
Task: T027 "Contract test for ChapterContent in tests/contract/test_chapters_contract.py"
Task: T028 "Integration test: chapter returns content in tests/integration/test_chapters_api.py"
Task: T032 "Unit test: ContentService in tests/unit/test_content_service.py"
Task: T033 "Unit test: AccessService in tests/unit/test_access_service.py"

# Then implement sequentially:
Task: T034 "ChapterService.get_chapter_by_id" (service layer)
Task: T035 "GET /chapters/{chapter_id} endpoint" (depends on T034)
Task: T036 "R2 503 error handling" (depends on T035)
Task: T037 "Verify all tests green" (depends on all above)
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (models, schemas, migrations)
2. Complete Phase 2: Foundational (ContentService, AccessService, router scaffolding)
3. Complete Phase 3: User Story 1 (GET /courses)
4. **STOP and VALIDATE**: Test US1 independently - learners can browse courses
5. Deploy/demo if ready

### Incremental Delivery

1. Complete Setup + Foundational -> Foundation ready
2. Add User Story 1 -> Test independently -> Deploy/Demo (MVP!)
3. Add User Story 2 -> Test independently -> Deploy/Demo (course details)
4. Add User Story 3 -> Test independently -> Deploy/Demo (chapter content!)
5. Add User Story 4 -> Test independently -> Deploy/Demo (navigation)
6. Add User Story 5 -> Test independently -> Deploy/Demo (versioning)
7. Each story adds value without breaking previous stories

### Suggested MVP Scope

**MVP = Phase 1 + Phase 2 + Phase 3 (User Story 1)**
- Delivers: Course catalog browsing with metadata
- Estimated tasks: T001-T019 (19 tasks)
- Independent test: `GET /courses` returns paginated course list

---

## Summary

| Metric | Count |
|--------|-------|
| **Total Tasks** | 56 |
| **Phase 1 (Setup)** | 8 |
| **Phase 2 (Foundational)** | 3 |
| **US1 Tasks (Browse Courses)** | 8 (5 test + 3 impl) |
| **US2 Tasks (Course Details)** | 7 (4 test + 3 impl) |
| **US3 Tasks (Read Chapter)** | 11 (7 test + 4 impl) |
| **US4 Tasks (Navigate Chapters)** | 7 (4 test + 3 impl) |
| **US5 Tasks (Versioned Content)** | 7 (4 test + 3 impl) |
| **Phase 8 (Polish)** | 5 |
| **Parallel Opportunities** | 30 tasks marked [P] |

---

## Notes

- [P] tasks = different files, no dependencies within the same phase
- [Story] label maps task to specific user story for traceability
- Each user story is independently completable and testable
- Tests MUST fail before implementing (TDD Red-Green-Refactor cycle)
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- All file paths are relative to repository root (`course-companion-FTE/`)
