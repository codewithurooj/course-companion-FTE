# Tasks: Foundational Infrastructure

**Input**: Design documents from `/specs/001-foundational-infrastructure/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/openapi.yaml
**Branch**: `001-foundational-infrastructure`
**Date**: 2026-02-05

**Tests**: Included — CLAUDE.md mandates TDD with 80%+ coverage for all features.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Web app**: `backend/src/`, `backend/tests/` (per plan.md structure)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization, dependency management, and basic file structure

- [x] T001 Create project directory structure per plan.md: `backend/src/`, `backend/src/api/`, `backend/src/models/`, `backend/src/schemas/`, `backend/tests/`, `backend/tests/unit/`, `backend/tests/integration/`, `backend/tests/contract/`, `backend/alembic/`, `backend/alembic/versions/`
- [x] T002 Create `backend/requirements.txt` with production dependencies: fastapi>=0.109.0, uvicorn[standard]>=0.27.0, sqlalchemy>=2.0.25, asyncpg>=0.29.0, pydantic>=2.6.0, pydantic-settings>=2.1.0, boto3>=1.34.0, alembic>=1.13.0, python-multipart>=0.0.6
- [x] T003 [P] Create `backend/requirements-dev.txt` with dev dependencies: pytest>=8.0.0, pytest-asyncio>=0.23.0, pytest-cov>=4.1.0, httpx>=0.26.0, factory-boy>=3.3.0
- [x] T004 [P] Create `backend/.env.example` documenting all required environment variables: ENVIRONMENT, DEBUG, APP_VERSION, DATABASE_URL, R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_BUCKET_NAME, CORS_ORIGINS
- [x] T005 [P] Create `__init__.py` files for all packages: `backend/src/__init__.py`, `backend/src/api/__init__.py`, `backend/src/models/__init__.py`, `backend/src/schemas/__init__.py`, `backend/tests/__init__.py`, `backend/tests/unit/__init__.py`, `backend/tests/integration/__init__.py`, `backend/tests/contract/__init__.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**CRITICAL**: No user story work can begin until this phase is complete

- [x] T006 Implement Pydantic Settings configuration in `backend/src/config.py` — Define `Settings` class with fields: environment (str, default "development"), debug (bool, default False), app_version (str, default "0.1.0"), database_url (str, required), r2_account_id (str, required), r2_access_key_id (str, required), r2_secret_access_key (str, required), r2_bucket_name (str, required), cors_origins (list[str], parsed from comma-separated env var). Use `pydantic-settings` BaseSettings with `SettingsConfigDict(env_file=".env")`. Export a singleton `get_settings()` function with `@lru_cache`.
- [x] T007 Implement async database engine setup in `backend/src/database.py` — Create async SQLAlchemy engine using `create_async_engine` with `postgresql+asyncpg://` URL from settings, pool_size=10, max_overflow=20. Create `AsyncSession` factory with `sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)`. Provide `get_db()` async generator for FastAPI dependency injection. Include `check_db_health()` function that executes `SELECT 1` and returns latency_ms. Handle connection errors gracefully (log error, return unhealthy status, do NOT crash).
- [x] T008 Implement SQLAlchemy base model in `backend/src/models/base.py` — Define `Base(DeclarativeBase)` with common fields: `id` (UUID PK, default uuid4), `created_at` (DateTime with timezone, server_default=func.now()), `updated_at` (DateTime with timezone, server_default=func.now(), onupdate=func.now()). Import UUID from `sqlalchemy.dialects.postgresql`.
- [x] T009 [P] Implement R2 storage client in `backend/src/storage.py` — Create `create_r2_client()` function using boto3 with custom endpoint_url (`https://{account_id}.r2.cloudflarestorage.com`), signature_version="s3v4", retries max_attempts=3. Provide `get_storage_client()` singleton. Include `check_storage_health()` function that performs HEAD request on bucket and returns latency_ms. Handle connection errors gracefully (log warning, return unhealthy status, do NOT crash).
- [x] T010 [P] Implement error response schemas in `backend/src/schemas/common.py` — Define `ErrorResponse` Pydantic model with fields: error (str), message (str), details (dict | None). This schema is used for consistent JSON error responses per openapi.yaml contract.
- [x] T011 Implement FastAPI application factory in `backend/src/main.py` — Create FastAPI app with title="Course Companion FTE API", version from settings, description from openapi.yaml. Include lifespan handler for startup/shutdown (initialize DB engine, R2 client). Set up CORS middleware using `CORSMiddleware` with origins from settings, allow_credentials=True, allow_methods=["GET","POST","PUT","DELETE","OPTIONS"], allow_headers=["*"]. Register API router from `backend/src/api/router.py`. Configure custom exception handlers returning `ErrorResponse` schema.
- [x] T012 Create main API router in `backend/src/api/router.py` — Define `APIRouter` that includes all sub-routers (health for now). Export as `api_router`.
- [x] T013 Create shared test fixtures in `backend/tests/conftest.py` — Set up pytest fixtures: `client` (async httpx.AsyncClient with app), `test_settings` (Settings override with test values), `mock_db_session` (mocked AsyncSession), `mock_storage_client` (mocked boto3 S3 client). Use `pytest-asyncio` mode auto. Override FastAPI dependencies for testing.

**Checkpoint**: Foundation ready — user story implementation can now begin

---

## Phase 3: User Story 1 — Backend Health Verification (Priority: P1) MVP

**Goal**: Expose a `/health` endpoint returning service status, timestamp, version, and component health (database + storage).

**Independent Test**: Send GET to `/health` → receive 200 OK JSON with status, timestamp, version, and components.database/storage statuses.

### Tests for User Story 1 (TDD — Write First, Verify FAIL)

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [x] T014 [P] [US1] Contract test for health endpoint response schema in `backend/tests/contract/test_health_contract.py` — Validate HealthResponse matches openapi.yaml contract: required fields (status, timestamp, version, components), HealthStatus enum values (healthy, degraded, unhealthy), ComponentHealth fields (status, latency_ms, message). Test both 200 and 503 response schemas.
- [x] T015 [P] [US1] Integration test for health endpoint in `backend/tests/integration/test_health_api.py` — Test scenarios from spec.md: (1) GET /health returns 200 with status, timestamp, version; (2) response includes database component status; (3) response includes storage component status; (4) degraded status when one component fails; (5) unhealthy/503 when critical component fails. Use httpx AsyncClient.
- [x] T016 [P] [US1] Unit test for database health check in `backend/tests/unit/test_database.py` — Test `check_db_health()`: (1) returns healthy with latency when DB reachable; (2) returns unhealthy with message when DB unreachable; (3) handles timeout gracefully.
- [x] T017 [P] [US1] Unit test for storage health check in `backend/tests/unit/test_storage.py` — Test `check_storage_health()`: (1) returns healthy with latency when R2 reachable; (2) returns unhealthy with message when R2 unreachable; (3) handles missing bucket gracefully.

### Implementation for User Story 1

- [x] T018 [P] [US1] Create health response schemas in `backend/src/schemas/health.py` — Define Pydantic models per openapi.yaml: `HealthStatus` (str Enum: healthy, degraded, unhealthy), `ComponentHealth` (status: HealthStatus, latency_ms: float | None, message: str | None), `HealthResponse` (status: HealthStatus, timestamp: datetime, version: str, components: dict[str, ComponentHealth]).
- [x] T019 [US1] Implement health check endpoint in `backend/src/api/health.py` — Create `GET /health` endpoint: call `check_db_health()` and `check_storage_health()` concurrently (asyncio.gather). Determine overall status: healthy (all healthy), degraded (some unhealthy), unhealthy (all unhealthy). Return HealthResponse with timestamp and version from settings. Return 200 for healthy/degraded, 503 for unhealthy. Target: <500ms response time (SC-001).
- [x] T020 [US1] Wire health router into main API router in `backend/src/api/router.py` — Include health router with prefix="" and tags=["Health"].
- [x] T021 [US1] Verify all US1 tests pass — Run `pytest backend/tests/contract/test_health_contract.py backend/tests/integration/test_health_api.py backend/tests/unit/test_database.py backend/tests/unit/test_storage.py -v` and confirm all green.

**Checkpoint**: Health endpoint fully functional — GET /health returns component-level status

---

## Phase 4: User Story 2 — API Documentation Access (Priority: P1)

**Goal**: Expose interactive API documentation at `/docs` (Swagger UI) and `/redoc` (ReDoc) with all endpoints documented.

**Independent Test**: Navigate to `/docs` → see Swagger UI; navigate to `/redoc` → see ReDoc; all endpoints show request/response schemas.

### Tests for User Story 2 (TDD — Write First, Verify FAIL)

- [x] T022 [P] [US2] Integration test for API documentation in `backend/tests/integration/test_docs_api.py` — Test scenarios from spec.md: (1) GET /docs returns 200 with HTML content; (2) GET /redoc returns 200 with HTML content; (3) GET /openapi.json returns valid OpenAPI schema with all endpoints; (4) OpenAPI schema contains health endpoint definition.

### Implementation for User Story 2

- [x] T023 [US2] Verify OpenAPI docs configuration in `backend/src/main.py` — Ensure FastAPI app has `docs_url="/docs"`, `redoc_url="/redoc"`, `openapi_url="/openapi.json"`. Verify API title, version, and description match openapi.yaml contract. No additional code needed if FastAPI defaults are correct — confirm and add any missing metadata.
- [x] T024 [US2] Verify all US2 tests pass — Run `pytest backend/tests/integration/test_docs_api.py -v` and confirm all green.

**Checkpoint**: API documentation accessible at /docs and /redoc with complete endpoint schemas

---

## Phase 5: User Story 3 — ChatGPT App Integration / CORS (Priority: P1)

**Goal**: Accept cross-origin requests from ChatGPT App domains with proper CORS headers on all endpoints.

**Independent Test**: Send cross-origin request from allowed origin → receive CORS headers; send from disallowed origin → request rejected.

### Tests for User Story 3 (TDD — Write First, Verify FAIL)

- [x] T025 [P] [US3] Integration test for CORS configuration in `backend/tests/integration/test_cors_api.py` — Test scenarios from spec.md: (1) Request from allowed origin includes Access-Control-Allow-Origin header; (2) OPTIONS preflight returns allowed methods, headers, origins; (3) Request from unauthorized origin does NOT include permissive CORS header; (4) Preflight response time is fast (verify response returned).
- [x] T026 [P] [US3] Unit test for CORS origins config parsing in `backend/tests/unit/test_config.py` — Test `Settings.cors_origins`: (1) parses comma-separated string into list; (2) handles single origin; (3) handles empty string; (4) strips whitespace from origins.

### Implementation for User Story 3

- [x] T027 [US3] Verify CORS middleware configuration in `backend/src/main.py` — Ensure CORSMiddleware is configured with: allow_origins from `settings.cors_origins`, allow_credentials=True, allow_methods=["GET","POST","PUT","DELETE","OPTIONS"], allow_headers=["*"]. Verify origins are loaded from CORS_ORIGINS env var. (CORS middleware was added in T011 — this task validates it works correctly with tests).
- [x] T028 [US3] Verify all US3 tests pass — Run `pytest backend/tests/integration/test_cors_api.py backend/tests/unit/test_config.py -v` and confirm all green.

**Checkpoint**: CORS configured — ChatGPT App can communicate with all API endpoints

---

## Phase 6: User Story 4 — Database Connectivity (Priority: P2)

**Goal**: Establish async PostgreSQL connection pool, define base models for User, Course, Chapter, Quiz, and support Alembic migrations.

**Independent Test**: Application starts with valid DB config → connection pool created; execute simple query → results returned; DB unreachable → graceful error.

### Tests for User Story 4 (TDD — Write First, Verify FAIL)

- [x] T029 [P] [US4] Unit test for database connection lifecycle in `backend/tests/unit/test_database.py` — Add tests: (1) engine created with correct pool_size from settings; (2) session factory creates valid AsyncSession; (3) `get_db()` yields session and closes properly; (4) application handles DB unreachable at startup gracefully (logs error, does not crash).
- [x] T030 [P] [US4] Unit test for SQLAlchemy models in `backend/tests/unit/test_models.py` — Test all models from data-model.md: (1) User model has email (unique), display_name, subscription_tier (enum, default FREE); (2) Course model has title, description, slug (unique), is_published (default False); (3) Chapter model has course_id (FK), title, content_path, order, estimated_minutes (default 15), is_free (default False), unique constraint on (course_id, order); (4) Quiz model has chapter_id (FK, unique), title, questions (JSONB), passing_score (default 70), quiz_type (enum, default PRACTICE); (5) All models inherit Base with id (UUID), created_at, updated_at.

### Implementation for User Story 4

- [x] T031 [P] [US4] Create User model in `backend/src/models/user.py` — Define `SubscriptionTier` enum (free, premium, pro, team) and `User(Base)` model with __tablename__="users", email (String(255), unique, not null, indexed), display_name (String(100), not null), subscription_tier (Enum, default FREE). Per data-model.md.
- [x] T032 [P] [US4] Create Course model in `backend/src/models/course.py` — Define `Course(Base)` with __tablename__="courses", title (String(200), not null), description (Text, nullable), slug (String(100), unique, not null, indexed), is_published (Boolean, default False). Add `chapters` relationship (back_populates="course", order_by="Chapter.order"). Per data-model.md.
- [x] T033 [P] [US4] Create Chapter model in `backend/src/models/chapter.py` — Define `Chapter(Base)` with __tablename__="chapters", course_id (UUID FK courses.id, CASCADE, not null, indexed), title (String(200), not null), content_path (String(500), nullable), order (Integer, not null), estimated_minutes (Integer, default 15), is_free (Boolean, default False). Add relationships: course (back_populates="chapters"), quiz (back_populates="chapter", uselist=False). Add UniqueConstraint("course_id", "order"). Per data-model.md.
- [x] T034 [P] [US4] Create Quiz model in `backend/src/models/quiz.py` — Define `QuizType` enum (practice, graded) and `Quiz(Base)` with __tablename__="quizzes", chapter_id (UUID FK chapters.id, CASCADE, unique, not null), title (String(200), not null), questions (JSONB, not null), passing_score (Integer, default 70), quiz_type (Enum, default PRACTICE). Add chapter relationship (back_populates="quiz"). Per data-model.md.
- [x] T035 [US4] Create models package init in `backend/src/models/__init__.py` — Import and re-export Base, User, Course, Chapter, Quiz, SubscriptionTier, QuizType for convenient access and Alembic model discovery.
- [x] T036 [US4] Configure Alembic for async migrations — Create `backend/alembic.ini` with sqlalchemy.url placeholder. Create `backend/alembic/env.py` with async engine support: import all models for autogenerate, use `run_async()` wrapper pattern from research.md (RQ-006). Create `backend/alembic/script.py.mako` template.
- [x] T037 [US4] Generate initial migration — Run `alembic revision --autogenerate -m "initial schema"` to create migration for users, courses, chapters, quizzes tables with all constraints and indexes from data-model.md.
- [x] T038 [US4] Verify all US4 tests pass — Run `pytest backend/tests/unit/test_database.py backend/tests/unit/test_models.py -v` and confirm all green.

**Checkpoint**: Database layer complete — async connection pool, 4 entity models, Alembic migrations ready

---

## Phase 7: User Story 5 — Content Storage Access (Priority: P2)

**Goal**: Connect to Cloudflare R2 via boto3 S3-compatible SDK to list objects and retrieve files.

**Independent Test**: List objects in test bucket → objects returned; retrieve test file → file content returned; invalid credentials → graceful error.

### Tests for User Story 5 (TDD — Write First, Verify FAIL)

- [x] T039 [P] [US5] Unit test for R2 storage client in `backend/tests/unit/test_storage.py` — Add tests: (1) `create_r2_client()` creates boto3 client with correct endpoint_url format; (2) client uses s3v4 signature version; (3) client has retry config with max_attempts=3; (4) `get_storage_client()` returns singleton; (5) handles invalid credentials gracefully.

### Implementation for User Story 5

- [x] T040 [US5] Enhance R2 storage client in `backend/src/storage.py` — Add `list_objects(prefix: str)` method to list objects in bucket. Add `get_object(key: str)` method to retrieve file content. Both methods should use the configured bucket name from settings. Handle `ClientError` exceptions and return meaningful error messages. (Core R2 client was created in T009 — this adds content operations).
- [x] T041 [US5] Verify all US5 tests pass — Run `pytest backend/tests/unit/test_storage.py -v` and confirm all green.

**Checkpoint**: R2 storage integration complete — can list and retrieve course content

---

## Phase 8: User Story 6 — Environment Configuration (Priority: P2)

**Goal**: Load environment-based configuration with type validation, fail-fast on missing required vars, and support dev/staging/production environments.

**Independent Test**: Set env vars → app uses correct values; missing required var → clear error message; type mismatch → validation error.

### Tests for User Story 6 (TDD — Write First, Verify FAIL)

- [x] T042 [P] [US6] Unit test for environment configuration in `backend/tests/unit/test_config.py` — Add tests: (1) Settings loads from environment variables; (2) Settings loads from .env file; (3) missing required DATABASE_URL raises ValidationError with clear message; (4) missing required R2 credentials raise ValidationError; (5) invalid ENVIRONMENT value is handled; (6) debug defaults to False; (7) app_version defaults to "0.1.0"; (8) type coercion works (string "true" → bool True); (9) settings values are sanitized.

### Implementation for User Story 6

- [x] T043 [US6] Enhance configuration validation in `backend/src/config.py` — Add field validators for: DATABASE_URL (must start with postgresql), R2_ACCOUNT_ID (non-empty), CORS_ORIGINS (parse comma-separated, strip whitespace). Add `@field_validator` decorators for type validation. Ensure clear error messages on validation failure. (Core Settings class was created in T006 — this adds validation hardening).
- [x] T044 [US6] Verify all US6 tests pass — Run `pytest backend/tests/unit/test_config.py -v` and confirm all green.

**Checkpoint**: Configuration system complete — environment-based settings with full validation

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories, coverage verification, final validation

- [x] T045 [P] Run full test suite with coverage — Execute `pytest backend/ --cov=backend/src --cov-report=html --cov-fail-under=80 -v` and verify 80%+ coverage across all modules.
- [x] T046 [P] Verify Phase 1 Zero-LLM compliance — Grep entire `backend/src/` for any LLM-related imports (openai, anthropic, langchain, etc.) and confirm zero matches (SC-008).
- [x] T047 Validate quickstart.md workflow — Follow `specs/001-foundational-infrastructure/quickstart.md` step by step: install deps, configure env, run migrations, start server, verify health endpoint, verify docs.
- [x] T048 [P] Verify OpenAPI contract compliance — Compare `GET /openapi.json` output against `specs/001-foundational-infrastructure/contracts/openapi.yaml` for HealthResponse schema match.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion — BLOCKS all user stories
- **User Story 1 - Health (Phase 3)**: Depends on Foundational — MVP target
- **User Story 2 - Docs (Phase 4)**: Depends on Foundational — can parallel with US1
- **User Story 3 - CORS (Phase 5)**: Depends on Foundational — can parallel with US1, US2
- **User Story 4 - Database (Phase 6)**: Depends on Foundational — can parallel with US1-3
- **User Story 5 - Storage (Phase 7)**: Depends on Foundational (T009) — can parallel with US4
- **User Story 6 - Config (Phase 8)**: Depends on Foundational (T006) — can parallel with US4-5
- **Polish (Phase 9)**: Depends on all user stories being complete

### User Story Dependencies

- **US1 (Health)**: Independent — uses database.py and storage.py from Foundational
- **US2 (Docs)**: Independent — uses main.py from Foundational
- **US3 (CORS)**: Independent — uses main.py and config.py from Foundational
- **US4 (Database)**: Independent — uses database.py and models/base.py from Foundational
- **US5 (Storage)**: Independent — uses storage.py from Foundational
- **US6 (Config)**: Independent — uses config.py from Foundational

### Within Each User Story

- Tests MUST be written and FAIL before implementation
- Schemas/models before services/endpoints
- Core implementation before integration
- Story complete before moving to next priority

### Parallel Opportunities

- T002, T003, T004, T005 can all run in parallel (Phase 1)
- T009, T010 can run in parallel with T006-T008 (Phase 2)
- T014, T015, T016, T017 can all run in parallel (US1 tests)
- T031, T032, T033, T034 can all run in parallel (US4 models)
- US1, US2, US3 can all start in parallel after Foundational
- US4, US5, US6 can all start in parallel after Foundational

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together (all write different files):
Task: "Contract test for health endpoint in backend/tests/contract/test_health_contract.py"
Task: "Integration test for health endpoint in backend/tests/integration/test_health_api.py"
Task: "Unit test for database health in backend/tests/unit/test_database.py"
Task: "Unit test for storage health in backend/tests/unit/test_storage.py"

# After tests fail (RED), implement in parallel:
Task: "Health response schemas in backend/src/schemas/health.py"
```

## Parallel Example: User Story 4

```bash
# Launch all US4 models together (all write different files):
Task: "Create User model in backend/src/models/user.py"
Task: "Create Course model in backend/src/models/course.py"
Task: "Create Chapter model in backend/src/models/chapter.py"
Task: "Create Quiz model in backend/src/models/quiz.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001-T005)
2. Complete Phase 2: Foundational (T006-T013)
3. Complete Phase 3: User Story 1 — Health Endpoint (T014-T021)
4. **STOP and VALIDATE**: GET /health returns full component status
5. Deploy/demo if ready

### Incremental Delivery

1. Setup + Foundational → Foundation ready
2. Add US1 (Health) → Test independently → Deploy/Demo (MVP!)
3. Add US2 (Docs) + US3 (CORS) → Test independently → Deploy/Demo
4. Add US4 (Database Models) + US5 (Storage) + US6 (Config) → Test independently → Deploy/Demo
5. Each story adds value without breaking previous stories

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together
2. Once Foundational is done:
   - Developer A: US1 (Health) + US2 (Docs)
   - Developer B: US3 (CORS) + US4 (Database Models)
   - Developer C: US5 (Storage) + US6 (Config)
3. Stories complete and integrate independently

---

## Summary

| Metric | Count |
|--------|-------|
| **Total Tasks** | 48 |
| **Setup Tasks** | 5 (T001-T005) |
| **Foundational Tasks** | 8 (T006-T013) |
| **US1 Tasks (Health)** | 8 (T014-T021) |
| **US2 Tasks (Docs)** | 3 (T022-T024) |
| **US3 Tasks (CORS)** | 4 (T025-T028) |
| **US4 Tasks (Database)** | 10 (T029-T038) |
| **US5 Tasks (Storage)** | 3 (T039-T041) |
| **US6 Tasks (Config)** | 3 (T042-T044) |
| **Polish Tasks** | 4 (T045-T048) |
| **Parallelizable Tasks** | 26 (marked [P]) |
| **Test Tasks** | 14 |
| **Implementation Tasks** | 30 |
| **Suggested MVP Scope** | Phase 1 + Phase 2 + US1 (21 tasks) |

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story is independently completable and testable
- Verify tests fail before implementing (RED → GREEN → REFACTOR)
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Zero LLM calls constraint (FR-018) verified in T046
- 80% coverage gate verified in T045
