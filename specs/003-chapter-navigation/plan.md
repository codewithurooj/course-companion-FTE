# Implementation Plan: Chapter Navigation System

**Branch**: `003-chapter-navigation` | **Date**: 2026-02-05 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/003-chapter-navigation/spec.md`

## Summary

Implement a Chapter Navigation System that provides deterministic next/previous chapter navigation, course table of contents, and user learning position tracking. **Phase 1 Zero-Backend-LLM constraint**: All navigation logic is purely deterministic based on chapter ordering and user authorization status—no LLM calls for path recommendations.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: FastAPI 0.109+, SQLAlchemy 2.0+ (async), asyncpg, pydantic-settings
**Storage**: PostgreSQL (Neon/Supabase) for chapter metadata and user positions
**Testing**: pytest, pytest-asyncio, pytest-cov, httpx (async client)
**Target Platform**: Linux server (Fly.io/Railway)
**Project Type**: Web application (backend API)
**Performance Goals**:
- Next/previous navigation < 100ms (SC-001)
- Table of contents < 200ms for 50 chapters (SC-002)
- 500 concurrent requests (SC-006)
**Constraints**:
- Zero LLM API calls (SC-007)
- Minimum 80% test coverage
- Deterministic responses based on chapter `order` field
**Scale/Scope**: 10K users, ~100 courses, ~1000 chapters, unlimited concurrent navigation requests

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| **I. Zero-Backend-LLM** | ✅ PASS | Navigation is purely deterministic using `order` field |
| **II. Selective Hybrid** | ✅ N/A | Phase 1 only, no hybrid features |
| **III. TDD (NON-NEGOTIABLE)** | ✅ PLANNED | Tests first in tasks.md, 80%+ coverage |
| **IV. Dual Frontend** | ✅ PASS | REST API supports both ChatGPT App and Web App |
| **V. Deterministic Backend** | ✅ PASS | All endpoints return deterministic data based on order/auth |
| **VI. Spec-Driven Development** | ✅ PASS | Full spec exists with 4 user stories + edge cases |
| **VII. Agent Skills** | ✅ N/A | Navigation API consumed by agent skills layer |
| **VIII. Freemium Model** | ✅ PASS | `is_locked` flag based on user tier and `is_premium` |
| **IX. Cost Efficiency** | ✅ PASS | No LLM costs, simple DB queries only |

**Constitution Check: PASSED** - All gates clear for Phase 1 chapter navigation.

## Project Structure

### Documentation (this feature)

```text
specs/003-chapter-navigation/
├── plan.md              # This file
├── research.md          # Phase 0 output - technical decisions
├── data-model.md        # Phase 1 output - navigation schemas
├── quickstart.md        # Phase 1 output - setup guide
├── contracts/           # Phase 1 output - OpenAPI specs
│   └── openapi.yaml     # API contract for navigation endpoints
└── tasks.md             # Phase 2 output (/sp.tasks command)
```

### Source Code (repository root)

```text
backend/
├── src/
│   ├── api/
│   │   └── navigation.py        # Navigation endpoints (next, prev, toc, current)
│   ├── models/
│   │   ├── chapter.py           # Chapter entity (from 002)
│   │   └── user_position.py     # UserPosition entity (new)
│   ├── services/
│   │   ├── navigation_service.py    # Navigation logic (next/prev ordering)
│   │   └── access_service.py        # Premium gating (from 002)
│   └── schemas/
│       ├── navigation.py        # Navigation response schemas
│       └── errors.py            # Error response schemas (from 002)
├── tests/
│   ├── contract/
│   │   └── test_navigation_contract.py
│   ├── integration/
│   │   └── test_navigation_api.py
│   └── unit/
│       └── test_navigation_service.py
```

**Structure Decision**: Extends backend/ structure from 001-foundational-infrastructure and 002-content-management. Adds navigation-specific API route, service, and a new UserPosition model for tracking learning position.

## Complexity Tracking

No violations - standard navigation logic within acceptable limits.

## Architecture Decisions

### AD-001: Navigation Resolution Strategy

**Decision**: Use direct database query with `order` field comparison for next/previous chapter resolution.

**Rationale**:
- Simple, predictable query: `ORDER BY order ASC/DESC LIMIT 1`
- No caching complexity needed for Phase 1
- Chapter order is stable within a course
- Meets <100ms performance requirement easily

**Alternatives Rejected**:
- Precomputed `next_chapter_id`/`prev_chapter_id` fields: Maintenance overhead when reordering, denormalization
- In-memory chapter graph: Over-engineering for sequential navigation

**Implementation**:
```python
async def get_next_chapter(chapter_id: UUID) -> ChapterMetadata | None:
    """Get next chapter by order, or None if last."""
    current = await get_chapter(chapter_id)
    return await db.execute(
        select(Chapter)
        .where(Chapter.course_id == current.course_id)
        .where(Chapter.order > current.order)
        .order_by(Chapter.order.asc())
        .limit(1)
    )
```

### AD-002: Lock Status Determination

**Decision**: Compute `is_locked` at request time based on chapter's `is_premium` flag and user's authorization tier.

**Rationale**:
- Single source of truth (chapter.is_premium + user.tier)
- No cache invalidation when user upgrades
- Consistent with 002-content-management access service

**Implementation**:
```python
def compute_is_locked(chapter: Chapter, user_tier: str | None) -> bool:
    """Return True if chapter is locked for this user."""
    if not chapter.is_premium:
        return False  # Free content, never locked
    if user_tier is None:
        return True  # Unauthenticated, premium is locked
    return user_tier not in ["premium", "pro", "team"]
```

### AD-003: User Position Tracking Architecture

**Decision**: Store user's current chapter position in a dedicated `user_positions` table with compound key (user_id, course_id).

**Rationale**:
- Supports multiple courses per user
- Fast lookup with indexed compound key
- `last_accessed` timestamp for resume feature
- Minimal storage footprint

**Alternatives Rejected**:
- Store in user profile table: Doesn't support multiple courses
- Store as progress entries: Progress tracking is separate feature (005)

### AD-004: Table of Contents Response Design

**Decision**: Return flat list of ChapterMetadata with completion status (when authenticated).

**Rationale**:
- Simple response structure
- Client can render hierarchically if needed
- Includes `is_locked` per chapter for UI gating
- `is_completed` only when user authenticated (avoids unnecessary joins)

**Response Shape**:
```json
{
  "course_id": "uuid",
  "course_title": "Course Name",
  "chapters": [
    {"id": "uuid", "title": "Intro", "order": 1, "is_locked": false, "is_completed": true},
    {"id": "uuid", "title": "Basics", "order": 2, "is_locked": false, "is_completed": false}
  ],
  "total_chapters": 10,
  "completed_count": 3  // Only when authenticated
}
```

### AD-005: Boundary Conditions Response Format

**Decision**: Return `null` for `next_chapter` or `previous_chapter` when at boundary (first/last chapter).

**Rationale**:
- Clear indicator for client to hide/disable navigation buttons
- No ambiguity vs. error states
- Consistent with common API patterns

**Response for Last Chapter**:
```json
{
  "current_chapter": {"id": "uuid", "title": "Final", "order": 10},
  "next_chapter": null,
  "previous_chapter": {"id": "uuid", "title": "Chapter 9", "order": 9}
}
```

## Implementation Phases

### Phase 0: Research (COMPLETED in research.md)
- Navigation query optimization patterns
- User position tracking best practices
- Lock status computation approaches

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
| Chapter reordering breaks navigation | Low | Medium | Query uses `order` field directly, always reflects current state |
| Invalid chapter_id in navigation | Medium | Low | Return 404 with clear error message (FR-011) |
| Performance degradation with many chapters | Low | Low | Indexed queries, <50 chapters typical |
| User position out of sync | Low | Medium | Position update is separate API call per spec |

## Success Criteria Mapping

| Spec Criterion | Implementation |
|----------------|----------------|
| SC-001: Next/prev < 100ms | Single indexed query with LIMIT 1 |
| SC-002: TOC < 200ms for 50 chapters | Batch chapter fetch, indexed course_id |
| SC-003: 100% lock accuracy | Server-side check on every request |
| SC-004: 100% position accuracy | Compound key lookup, no caching |
| SC-005: 100% correct order | Query uses `order` field, never chapter_id |
| SC-006: 500 concurrent requests | Async endpoints, connection pooling |
| SC-007: Zero LLM calls | All logic is deterministic DB queries |
| SC-008: 100% completion accuracy | Join with progress table when authenticated |

## API Endpoints Summary

| Endpoint | Method | Description | Status |
|----------|--------|-------------|--------|
| `/chapters/{chapter_id}/next` | GET | Get next chapter metadata | Planned |
| `/chapters/{chapter_id}/previous` | GET | Get previous chapter metadata | Planned |
| `/courses/{course_id}/toc` | GET | Get table of contents | Planned |
| `/users/{user_id}/current-chapter` | GET | Get user's current position | Planned |

## Dependencies

This feature depends on:
- **002-content-management**: Provides Chapter model with `order` and `is_premium` fields
- **User authentication system**: Provides user identity and tier information (assumed external)
- **Progress tracking system**: Provides `is_completed` status (will read from 005-progress-tracking)

This feature is depended on by:
- **005-progress-tracking**: Uses navigation to update current position
- **ChatGPT App Skills**: Uses navigation endpoints for "next chapter" recommendations

## Next Steps

1. Run `/sp.tasks` to generate TDD task list
2. Implement following Red-Green-Refactor cycle
3. Verify 80%+ test coverage before completion
