# Feature Specification: Foundational Infrastructure

**Feature Branch**: `001-foundational-infrastructure`
**Created**: 2026-02-04
**Status**: Draft
**Input**: Setup the foundational infrastructure for Course Companion FTE including FastAPI project structure, PostgreSQL database connection, Cloudflare R2 bucket integration, environment configuration, base models, health check endpoint, CORS configuration, and OpenAPI documentation. Phase 1 with zero LLM calls in backend.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Backend Health Verification (Priority: P1)

As a DevOps engineer or developer, I need to verify the backend service is running and healthy so that I can confirm successful deployment and monitor service availability.

**Why this priority**: Health checks are the most fundamental infrastructure requirement - without them, you cannot verify any other functionality works or monitor production systems.

**Independent Test**: Can be fully tested by sending a GET request to the health endpoint and receiving a 200 OK response with service status information.

**Acceptance Scenarios**:

1. **Given** the backend service is running, **When** I send a GET request to `/health`, **Then** I receive a 200 OK response with JSON containing service status, timestamp, and version.
2. **Given** the database connection is configured, **When** I request the health endpoint, **Then** the response includes database connectivity status.
3. **Given** the R2 storage is configured, **When** I request the health endpoint, **Then** the response includes storage connectivity status.

---

### User Story 2 - API Documentation Access (Priority: P1)

As a developer integrating with the Course Companion API, I need to access interactive API documentation so that I can understand available endpoints and test them directly.

**Why this priority**: Documentation enables all other development work - ChatGPT App integration and future frontend development depend on understanding the API contract.

**Independent Test**: Can be fully tested by navigating to the documentation URL and viewing the interactive Swagger UI with all endpoints listed.

**Acceptance Scenarios**:

1. **Given** the backend is running, **When** I navigate to `/docs`, **Then** I see the Swagger UI with all available endpoints documented.
2. **Given** the backend is running, **When** I navigate to `/redoc`, **Then** I see the ReDoc alternative documentation view.
3. **Given** an endpoint is documented, **When** I view its details, **Then** I see request/response schemas, parameters, and example payloads.

---

### User Story 3 - ChatGPT App Integration (Priority: P1)

As a ChatGPT App developer, I need the backend to accept cross-origin requests so that the ChatGPT interface can communicate with Course Companion APIs.

**Why this priority**: CORS configuration is essential for the primary Phase 1 interface (ChatGPT App) to function at all.

**Independent Test**: Can be fully tested by making a cross-origin request from a different domain and receiving proper CORS headers in the response.

**Acceptance Scenarios**:

1. **Given** a request originates from the ChatGPT App domain, **When** the request is sent to any API endpoint, **Then** the response includes appropriate CORS headers allowing the request.
2. **Given** a preflight OPTIONS request is sent, **When** the server processes it, **Then** it returns the allowed methods, headers, and origins.
3. **Given** CORS is configured, **When** a request comes from an unauthorized origin, **Then** the request is rejected with appropriate error response.

---

### User Story 4 - Database Connectivity (Priority: P2)

As a backend service, I need to connect to a PostgreSQL database so that user progress, quiz results, and course data can be persisted reliably.

**Why this priority**: Database connectivity enables all data persistence features but is not directly user-facing in Phase 1.

**Independent Test**: Can be fully tested by establishing a database connection and executing a simple query to verify connectivity.

**Acceptance Scenarios**:

1. **Given** valid database credentials in environment variables, **When** the application starts, **Then** it establishes a connection pool to the PostgreSQL database.
2. **Given** the database is unreachable, **When** the application starts, **Then** it logs an error and reports unhealthy status (does not crash).
3. **Given** an active database connection, **When** a query is executed, **Then** results are returned within acceptable latency.

---

### User Story 5 - Content Storage Access (Priority: P2)

As a backend service, I need to connect to Cloudflare R2 storage so that course content (chapters, quizzes, media) can be retrieved and served to users.

**Why this priority**: R2 integration enables content delivery but depends on health check and database being operational first.

**Independent Test**: Can be fully tested by listing objects in a test bucket or retrieving a known test file.

**Acceptance Scenarios**:

1. **Given** valid R2 credentials in environment variables, **When** the application initializes, **Then** it creates an S3-compatible client configured for R2.
2. **Given** a valid bucket name, **When** requesting to list objects, **Then** the service returns the list of available objects.
3. **Given** invalid R2 credentials, **When** the application starts, **Then** it logs a warning and reports storage as unavailable in health check.

---

### User Story 6 - Environment Configuration (Priority: P2)

As a developer deploying the application, I need environment-based configuration so that I can run the same codebase in development, staging, and production with different settings.

**Why this priority**: Configuration management is infrastructure that supports all other features but is not directly testable by end users.

**Independent Test**: Can be fully tested by setting different environment variables and verifying the application uses the correct values.

**Acceptance Scenarios**:

1. **Given** a `.env` file exists, **When** the application starts, **Then** it loads all defined environment variables.
2. **Given** a required environment variable is missing, **When** the application starts, **Then** it fails fast with a clear error message indicating the missing variable.
3. **Given** environment variables are set, **When** accessing configuration, **Then** values are type-validated and sanitized.

---

### Edge Cases

- What happens when the database connection is lost mid-operation? The service should handle connection drops gracefully and attempt reconnection.
- How does the system handle malformed environment variables? Type validation should fail fast with descriptive errors.
- What happens when R2 bucket doesn't exist? The health check should report storage as unavailable without crashing the service.
- How does the system behave under database connection pool exhaustion? Should queue requests and timeout gracefully.

## Requirements *(mandatory)*

### Functional Requirements

**Project Structure**
- **FR-001**: System MUST follow a modular FastAPI project structure with separate directories for API routes, models, services, and configuration.
- **FR-002**: System MUST include a `requirements.txt` or `pyproject.toml` for dependency management.
- **FR-003**: System MUST include a `.env.example` file documenting all required environment variables.

**Database**
- **FR-004**: System MUST connect to PostgreSQL using async connection pooling (asyncpg).
- **FR-005**: System MUST define SQLAlchemy/SQLModel base models for User, Course, Chapter, and Quiz entities.
- **FR-006**: System MUST support database migrations using Alembic.
- **FR-007**: System MUST handle database connection failures gracefully without crashing.

**Storage**
- **FR-008**: System MUST connect to Cloudflare R2 using S3-compatible SDK (boto3).
- **FR-009**: System MUST support configurable bucket names via environment variables.
- **FR-010**: System MUST handle R2 connection failures gracefully without crashing.

**Configuration**
- **FR-011**: System MUST load configuration from environment variables using Pydantic Settings.
- **FR-012**: System MUST validate all configuration values at startup with type checking.
- **FR-013**: System MUST fail fast with clear error messages for missing required configuration.

**API Infrastructure**
- **FR-014**: System MUST expose a `/health` endpoint returning JSON with service status.
- **FR-015**: System MUST serve OpenAPI documentation at `/docs` (Swagger UI) and `/redoc`.
- **FR-016**: System MUST configure CORS to allow requests from ChatGPT App origins.
- **FR-017**: System MUST return proper JSON error responses with consistent structure.

**Phase 1 Constraint**
- **FR-018**: System MUST NOT include any LLM API calls or AI inference code in the backend.

### Key Entities

- **User**: Represents a learner using the platform. Key attributes: unique identifier, email, display name, subscription tier, creation timestamp.
- **Course**: Represents a complete learning course. Key attributes: unique identifier, title, description, list of chapters, creation timestamp.
- **Chapter**: Represents a single unit of learning content within a course. Key attributes: unique identifier, course reference, title, content reference (R2 path), order/sequence, estimated duration.
- **Quiz**: Represents an assessment tied to a chapter. Key attributes: unique identifier, chapter reference, questions, passing score threshold, quiz type (practice/graded).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Health endpoint responds within 500ms including database and storage checks.
- **SC-002**: Application starts successfully within 10 seconds with valid configuration.
- **SC-003**: API documentation loads completely within 3 seconds.
- **SC-004**: CORS preflight requests complete within 100ms.
- **SC-005**: Database connection pool supports at least 10 concurrent connections.
- **SC-006**: Application handles 100 concurrent health check requests without errors.
- **SC-007**: All environment validation errors are reported within 2 seconds of startup.
- **SC-008**: Zero LLM API calls exist in the backend codebase (Phase 1 compliance).

## Assumptions

- PostgreSQL database will be hosted on Neon or Supabase with standard connection string format.
- Cloudflare R2 credentials follow AWS S3-compatible format (access key, secret key, endpoint URL).
- ChatGPT App origins will be provided as a comma-separated list in environment variables.
- Python 3.11+ will be used as the runtime environment.
- The application will be deployed to Fly.io or Railway with standard environment variable injection.
- Development environment uses a local `.env` file while production uses platform-injected variables.

## Dependencies

- **External Services**: Neon/Supabase PostgreSQL, Cloudflare R2
- **Python Packages**: FastAPI, Uvicorn, SQLAlchemy/SQLModel, asyncpg, boto3, pydantic-settings, alembic
- **Development Tools**: pytest, httpx (for testing), python-dotenv

## Out of Scope

- User authentication and authorization (separate feature)
- Actual course content creation or upload
- Quiz logic and grading (separate feature)
- Progress tracking endpoints (separate feature)
- Frontend implementation
- Any LLM/AI integration (Phase 2+)
