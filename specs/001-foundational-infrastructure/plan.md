# Implementation Plan: Foundational Infrastructure

**Branch**: `001-foundational-infrastructure` | **Date**: 2026-02-05 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-foundational-infrastructure/spec.md`

## Summary

Set up foundational infrastructure for Course Companion FTE: FastAPI project structure with async PostgreSQL (via asyncpg/SQLAlchemy), Cloudflare R2 integration (via boto3 S3-compatible SDK), Pydantic Settings configuration, health endpoints, CORS for ChatGPT App, and OpenAPI documentation. **Phase 1 Zero-Backend-LLM constraint**: No LLM calls in backend.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: FastAPI 0.109+, SQLAlchemy 2.0+ (async), asyncpg, boto3, pydantic-settings, alembic, uvicorn
**Storage**: PostgreSQL (Neon/Supabase), Cloudflare R2 (S3-compatible)
**Testing**: pytest, pytest-asyncio, pytest-cov, httpx (async client), factory-boy
**Target Platform**: Linux server (Fly.io/Railway)
**Project Type**: Web application (backend only for Phase 1)
**Performance Goals**: Health endpoint < 500ms, startup < 10s, 100 concurrent requests
**Constraints**: Zero LLM API calls, minimum 80% test coverage, 10+ database connections
**Scale/Scope**: 10K users, 6 API endpoints (Phase 1 core)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| **I. Zero-Backend-LLM** | ✅ PASS | No LLM calls - purely deterministic infrastructure |
| **II. Selective Hybrid** | ✅ N/A | Phase 1 only, no hybrid features |
| **III. TDD (NON-NEGOTIABLE)** | ✅ PLANNED | Tests first in tasks.md, 80%+ coverage target |
| **IV. Dual Frontend** | ✅ PASS | Backend-only, supports ChatGPT App via CORS |
| **V. Deterministic Backend** | ✅ PASS | All endpoints return deterministic data |
| **VI. Spec-Driven Development** | ✅ PASS | Full spec exists, this plan follows |
| **VII. Agent Skills** | ✅ N/A | Skills layer built on top of this infrastructure |
| **VIII. Freemium Model** | ✅ PREPARED | Base entities support tier field |
| **IX. Cost Efficiency** | ✅ PASS | No LLM costs, standard infrastructure costs only |

**Constitution Check: PASSED** - All gates clear for Phase 1 infrastructure.

## Project Structure

### Documentation (this feature)

```text
specs/001-foundational-infrastructure/
├── plan.md              # This file
├── research.md          # Phase 0 output - technical decisions
├── data-model.md        # Phase 1 output - entity schemas
├── quickstart.md        # Phase 1 output - setup guide
├── contracts/           # Phase 1 output - OpenAPI specs
│   └── openapi.yaml     # API contract
└── tasks.md             # Phase 2 output (/sp.tasks command)
```

### Source Code (repository root)

```text
backend/
├── src/
│   ├── __init__.py
│   ├── main.py              # FastAPI app entry point
│   ├── config.py            # Pydantic Settings configuration
│   ├── database.py          # Async SQLAlchemy setup
│   ├── storage.py           # R2/S3 client setup
│   ├── api/
│   │   ├── __init__.py
│   │   ├── router.py        # Main router
│   │   └── health.py        # Health check endpoint
│   ├── models/
│   │   ├── __init__.py
│   │   ├── base.py          # SQLAlchemy base model
│   │   ├── user.py          # User entity
│   │   ├── course.py        # Course entity
│   │   ├── chapter.py       # Chapter entity
│   │   └── quiz.py          # Quiz entity
│   └── schemas/
│       ├── __init__.py
│       ├── health.py        # Health response schema
│       └── common.py        # Shared schemas (errors, etc.)
├── tests/
│   ├── conftest.py          # Shared fixtures
│   ├── contract/
│   │   ├── __init__.py
│   │   └── test_health_contract.py
│   ├── integration/
│   │   ├── __init__.py
│   │   └── test_health_api.py
│   └── unit/
│       ├── __init__.py
│       ├── test_config.py
│       ├── test_database.py
│       └── test_storage.py
├── alembic/
│   ├── env.py
│   └── versions/
├── alembic.ini
├── requirements.txt
├── requirements-dev.txt
├── .env.example
└── README.md
```

**Structure Decision**: Web application structure with backend/ directory. Phase 1 is backend-only; frontend/ will be added in Phase 3.

## Complexity Tracking

No violations - standard infrastructure complexity within acceptable limits.

## Architecture Decisions

### AD-001: Async SQLAlchemy over Sync

**Decision**: Use SQLAlchemy 2.0 async mode with asyncpg driver.

**Rationale**:
- FastAPI is async-native; sync DB blocks the event loop
- asyncpg provides best PostgreSQL performance for Python async
- SQLAlchemy 2.0 has mature async support

**Alternatives Rejected**:
- SQLModel: Less mature async support, limited features
- Raw asyncpg: No ORM, more boilerplate for migrations
- Sync SQLAlchemy: Blocks FastAPI's event loop

### AD-002: Pydantic Settings for Configuration

**Decision**: Use `pydantic-settings` for environment configuration with validation.

**Rationale**:
- Type-safe configuration with automatic parsing
- Integrates naturally with FastAPI's Pydantic ecosystem
- Built-in .env file support
- Clear error messages for missing/invalid config

**Alternatives Rejected**:
- python-dotenv alone: No type validation
- dynaconf: Additional dependency with similar capabilities
- Manual os.environ: No validation, error-prone

### AD-003: boto3 for R2 Integration

**Decision**: Use boto3 with S3-compatible endpoint configuration for Cloudflare R2.

**Rationale**:
- R2 is S3-compatible; boto3 is the standard Python AWS SDK
- Widely documented, battle-tested
- Simple endpoint override for R2

**Alternatives Rejected**:
- aiobotocore: Adds async complexity without clear benefits for file operations
- Direct HTTP: Reinventing S3 protocol handling

### AD-004: Alembic for Migrations

**Decision**: Use Alembic for database schema migrations.

**Rationale**:
- Standard SQLAlchemy companion
- Supports autogenerate from models
- Version-controlled schema changes

**Alternatives Rejected**:
- Raw SQL migrations: No autogeneration, more manual work
- Other ORMs: Would require switching from SQLAlchemy

## Implementation Phases

### Phase 0: Research (COMPLETED in research.md)
- Python async patterns for FastAPI
- SQLAlchemy 2.0 async setup
- Cloudflare R2 boto3 configuration
- Pydantic Settings best practices

### Phase 1: Design (COMPLETED in this plan)
- Data model design (data-model.md)
- API contracts (contracts/openapi.yaml)
- Quickstart guide (quickstart.md)

### Phase 2: Tasks (via /sp.tasks)
- TDD implementation tasks
- Test-first approach

## Risk Analysis

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Neon/Supabase connection limits | Low | Medium | Connection pooling, monitor usage |
| R2 credential rotation | Low | Low | Documented env variable update process |
| Async complexity | Medium | Low | Follow established patterns, comprehensive tests |

## Success Criteria Mapping

| Spec Criterion | Implementation |
|----------------|----------------|
| SC-001: Health < 500ms | Async health check, connection pool |
| SC-002: Startup < 10s | Lazy initialization, fast config load |
| SC-003: Docs < 3s | Standard FastAPI docs generation |
| SC-004: CORS preflight < 100ms | FastAPI CORSMiddleware |
| SC-005: 10+ DB connections | SQLAlchemy pool_size configuration |
| SC-006: 100 concurrent health | Async endpoints, no blocking |
| SC-007: Config errors < 2s | Pydantic Settings validation at startup |
| SC-008: Zero LLM calls | Code review, no LLM imports/calls |

## Next Steps

1. Run `/sp.tasks` to generate TDD task list
2. Implement following Red-Green-Refactor cycle
3. Verify 80%+ test coverage before completion
