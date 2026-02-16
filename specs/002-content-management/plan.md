# Implementation Plan: Content Management System

**Branch**: `002-content-management` | **Date**: 2026-02-05 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/002-content-management/spec.md`

## Summary

Implement a Content Management System that serves course content from Cloudflare R2, provides REST APIs for courses and chapters, supports content versioning, and enforces premium content gating. **Phase 1 Zero-Backend-LLM constraint**: Content is served verbatim with no LLM processing—all intelligent explanation is delegated to ChatGPT.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: FastAPI 0.109+, SQLAlchemy 2.0+ (async), asyncpg, boto3, pydantic-settings
**Storage**: PostgreSQL (Neon/Supabase) for metadata, Cloudflare R2 for content files
**Testing**: pytest, pytest-asyncio, pytest-cov, httpx (async client)
**Target Platform**: Linux server (Fly.io/Railway)
**Project Type**: Web application (backend API)
**Performance Goals**:
- Course list < 500ms (SC-001: up to 100 courses)
- Chapter content < 300ms (SC-002: up to 500KB)
- 100 concurrent requests (SC-008)
**Constraints**:
- Zero LLM API calls
- Minimum 80% test coverage
- Content served verbatim (100% fidelity - SC-003)
**Scale/Scope**: 10K users, ~100 courses, ~1000 chapters

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| **I. Zero-Backend-LLM** | ✅ PASS | Content served verbatim, no LLM processing |
| **II. Selective Hybrid** | ✅ N/A | Phase 1 only, no hybrid features |
| **III. TDD (NON-NEGOTIABLE)** | ✅ PLANNED | Tests first in tasks.md, 80%+ coverage |
| **IV. Dual Frontend** | ✅ PASS | REST API supports both ChatGPT App and Web App |
| **V. Deterministic Backend** | ✅ PASS | All content endpoints return deterministic data |
| **VI. Spec-Driven Development** | ✅ PASS | Full spec exists with 5 user stories |
| **VII. Agent Skills** | ✅ N/A | Content API consumed by agent skills layer |
| **VIII. Freemium Model** | ✅ PASS | Premium gating via is_premium flag on chapters |
| **IX. Cost Efficiency** | ✅ PASS | No LLM costs, R2 egress only (~$0.015/GB) |

**Constitution Check: PASSED** - All gates clear for Phase 1 content management.

## Project Structure

### Documentation (this feature)

```text
specs/002-content-management/
├── plan.md              # This file
├── research.md          # Phase 0 output - technical decisions
├── data-model.md        # Phase 1 output - entity schemas & versioning
├── quickstart.md        # Phase 1 output - setup guide
├── contracts/           # Phase 1 output - OpenAPI specs
│   └── openapi.yaml     # API contract for content endpoints
└── tasks.md             # Phase 2 output (/sp.tasks command)
```

### Source Code (repository root)

```text
backend/
├── src/
│   ├── api/
│   │   ├── courses.py       # GET /courses, GET /courses/{id}
│   │   └── chapters.py      # GET /chapters/{id}, GET /courses/{id}/chapters
│   ├── models/
│   │   ├── course.py        # Course entity (from 001)
│   │   ├── chapter.py       # Chapter entity (enhanced with versioning)
│   │   └── content_version.py  # Content version tracking
│   ├── services/
│   │   ├── content_service.py  # R2 content retrieval
│   │   └── access_service.py   # Premium gating logic
│   └── schemas/
│       ├── course.py        # Course Pydantic schemas
│       ├── chapter.py       # Chapter Pydantic schemas
│       └── errors.py        # Error response schemas
├── tests/
│   ├── contract/
│   │   ├── test_courses_contract.py
│   │   └── test_chapters_contract.py
│   ├── integration/
│   │   ├── test_courses_api.py
│   │   └── test_chapters_api.py
│   └── unit/
│       ├── test_content_service.py
│       └── test_access_service.py
```

**Structure Decision**: Extends backend/ structure from 001-foundational-infrastructure. Adds content-specific API routes, services, and test files.

## Complexity Tracking

No violations - standard content management complexity within acceptable limits.

## Architecture Decisions

### AD-001: Content Storage Pattern

**Decision**: Store content files in R2 with database references via `content_path`.

**Rationale**:
- R2 optimized for large file serving (up to 5GB per object)
- Database stores metadata only (fast queries)
- Content path pattern: `courses/{course_slug}/chapters/{chapter_order}.md`

**Alternatives Rejected**:
- Store content in database BLOB: Poor query performance, larger backups
- Store content inline in chapter table: Limits to database row size

### AD-002: Content Versioning Strategy

**Decision**: Append version suffix to content path, track in separate `content_versions` table.

**Rationale**:
- R2 doesn't have native versioning enabled by default
- Explicit versioning gives full control over version lifecycle
- Version path pattern: `courses/{slug}/chapters/{order}_v{version}.md`
- Latest pointer in chapter table, history in content_versions

**Alternatives Rejected**:
- R2 native versioning: Requires bucket configuration, less explicit control
- Copy-on-write in same path: Naming collisions, harder to manage

### AD-003: Premium Content Gating Implementation

**Decision**: Check `is_premium` flag at API layer before content retrieval.

**Rationale**:
- Fast check before expensive R2 operation
- Consistent 403 response structure
- Access logic isolated in `access_service.py`

**Implementation**:
```python
async def check_chapter_access(chapter: Chapter, user_tier: str) -> bool:
    if not chapter.is_premium:
        return True  # Free content
    return user_tier in ["premium", "pro", "team"]
```

### AD-004: Content Response Structure

**Decision**: Return content with metadata wrapper for client flexibility.

**Rationale**:
- Clients may need metadata alongside content
- Supports streaming for large content (>500KB)
- Consistent response shape across all content endpoints

**Response Structure**:
```json
{
  "id": "uuid",
  "title": "Chapter Title",
  "content": "# Markdown content...",
  "content_type": "text/markdown",
  "version": 1,
  "is_premium": false,
  "estimated_minutes": 15
}
```

## Implementation Phases

### Phase 0: Research (COMPLETED in research.md)
- R2 content retrieval patterns
- Content versioning strategies
- Premium gating best practices
- Large content streaming

### Phase 1: Design (COMPLETED in this plan)
- Data model design (data-model.md)
- API contracts (contracts/openapi.yaml)
- Quickstart guide (quickstart.md)

### Phase 2: Tasks (via /sp.tasks)
- TDD implementation tasks
- Test-first approach per user story

## Risk Analysis

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| R2 temporarily unavailable | Low | High | Return 503 with retry-after header (per spec edge case) |
| Large content timeout | Medium | Medium | Implement streaming for content >500KB |
| Version conflicts | Low | Low | Database constraints ensure version uniqueness |
| Premium bypass attempts | Low | High | Server-side check before any content access |

## Success Criteria Mapping

| Spec Criterion | Implementation |
|----------------|----------------|
| SC-001: Courses list < 500ms | Async DB query, indexed slug field |
| SC-002: Chapter content < 300ms | R2 direct fetch, connection pooling |
| SC-003: 100% content fidelity | Return raw bytes, no transformation |
| SC-004: 100% premium blocking | Access check before R2 fetch |
| SC-005: 99.9% availability | Health check monitors R2, graceful degradation |
| SC-006: Consistent JSON errors | Standard error schema in responses |
| SC-007: Version retrieval < 500ms | Indexed version lookup |
| SC-008: 100 concurrent requests | Async endpoints, connection pooling |

## API Endpoints Summary

| Endpoint | Method | Description | Status |
|----------|--------|-------------|--------|
| `/courses` | GET | List all courses with metadata | Planned |
| `/courses/{course_id}` | GET | Get course details with chapter preview | Planned |
| `/courses/{course_id}/chapters` | GET | List chapters in order | Planned |
| `/chapters/{chapter_id}` | GET | Get chapter content (verbatim) | Planned |
| `/chapters/{chapter_id}?version={n}` | GET | Get specific content version | Planned |

## Dependencies

This feature depends on:
- **001-foundational-infrastructure**: Database, R2 client, base models, health endpoints

This feature is depended on by:
- **003-chapter-navigation**: Uses chapter endpoints for next/previous
- **004-rule-based-quiz**: Quizzes attached to chapters
- **005-progress-tracking**: Tracks chapter completion

## Next Steps

1. Run `/sp.tasks` to generate TDD task list
2. Implement following Red-Green-Refactor cycle
3. Verify 80%+ test coverage before completion
