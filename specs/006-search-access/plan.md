# Implementation Plan: Search and Access Control System

**Branch**: `006-search-access` | **Date**: 2026-02-08 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/006-search-access/spec.md`

## Summary

Implement a keyword-based search system using PostgreSQL full-text search (tsvector/tsquery with GIN index) and a standalone access control endpoint that returns structured access decisions with upgrade prompts for denied users. Both features are deterministic (zero LLM calls) per Phase 1 constraints. The search endpoint enables learners to find content quickly across chapters; the access endpoint enables the ChatGPT frontend to check tier-based gating before serving content.

## Technical Context

**Language/Version**: Python 3.11, FastAPI 0.109+
**Primary Dependencies**: SQLAlchemy 2.0 (async), asyncpg, Pydantic 2.6+
**Storage**: PostgreSQL (Neon/Supabase) with FTS extensions; Cloudflare R2 for content files
**Testing**: pytest 8.0+, pytest-asyncio, pytest-cov, httpx
**Target Platform**: Linux server (Fly.io/Railway)
**Project Type**: Web application (backend API)
**Performance Goals**: Search <1s p95 (SC-002); Access check <100ms p99 (SC-003)
**Constraints**: Zero backend LLM calls; 80% minimum test coverage
**Scale/Scope**: 10K users, ~50-200 chapters per course

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| I. Zero-Backend-LLM | PASS | Search uses PostgreSQL FTS only; access uses rule-based logic |
| II. Selective Hybrid | N/A | No hybrid features in this spec |
| III. TDD | PASS | Tests written first per task ordering |
| IV. Dual Frontend | PASS | API-only; works with both ChatGPT App and future Web App |
| V. Deterministic Backend | PASS | FTS + rule-based access = fully deterministic |
| VI. Spec-Driven | PASS | This plan follows spec.md requirements |
| VII. Agent Skills | N/A | No new skills needed for search/access endpoints |
| VIII. Freemium Model | PASS | Access control implements exact tier structure from constitution |
| IX. Cost Efficiency | PASS | PostgreSQL FTS has zero marginal cost per query |

**Post-Phase 1 Re-check**: All gates still pass. No constitution violations in design.

## Project Structure

### Documentation (this feature)

```text
specs/006-search-access/
├── plan.md              # This file
├── spec.md              # Feature specification
├── research.md          # Phase 0 research findings
├── data-model.md        # Entity and schema definitions
├── quickstart.md        # Setup and test guide
├── contracts/
│   ├── search-api.yaml  # OpenAPI contract for GET /search
│   └── access-api.yaml  # OpenAPI contract for GET /access/check
└── checklists/
    └── requirements.md  # Spec quality checklist
```

### Source Code (repository root)

```text
backend/
├── src/
│   ├── api/
│   │   ├── router.py           # MODIFY: Add search + access routers
│   │   ├── search.py           # NEW: GET /search endpoint
│   │   └── access.py           # NEW: GET /access/check endpoint
│   ├── models/
│   │   ├── chapter.py          # MODIFY: Add searchable_content, search_vector columns
│   │   └── __init__.py         # No change (Chapter already exported)
│   ├── schemas/
│   │   ├── search.py           # NEW: SearchResponse, SearchResult
│   │   ├── access.py           # NEW: AccessDecision, UpgradePrompt
│   │   └── errors.py           # MODIFY: Add INVALID_QUERY error code
│   ├── services/
│   │   ├── search_service.py   # NEW: SearchService with FTS logic
│   │   └── access_service.py   # MODIFY: Add get_access_decision(), TIER_CONFIG
│   └── config.py               # No change
├── tests/
│   ├── contract/
│   │   ├── test_search_contracts.py   # NEW
│   │   └── test_access_contracts.py   # NEW
│   ├── integration/
│   │   ├── test_search_api.py         # NEW
│   │   └── test_access_api.py         # NEW
│   └── unit/
│       ├── test_search_service.py     # NEW
│       └── test_access_service.py     # MODIFY: Add upgrade prompt tests
├── alembic/
│   └── versions/
│       └── 006_search_access.py       # NEW: Migration
```

**Structure Decision**: Extends existing web application structure. New files follow established patterns (singleton services, Pydantic schemas, APIRouter-based endpoints).

## Complexity Tracking

No constitution violations. No complexity justifications needed.

---

## Design Decisions

### D1: Search on DB Columns vs R2 Content

**Problem**: Chapter content lives in R2 (not in DB). The `chapters` table only has `title`, `content_path`, `order`.

**Decision**: Add `searchable_content` TEXT column to `chapters` table.

**Rationale**:
- Searching R2 at query time would be extremely slow and non-deterministic
- A denormalized text column in PostgreSQL enables FTS indexing
- Content is populated during chapter creation/update (existing workflow)
- Tradeoff: slight data duplication, but content excerpts are small

**Alternative Rejected**: Real-time R2 content fetching — too slow, breaks <1s performance target.

### D2: Query Parser Function

**Problem**: Need to convert user search input to tsquery safely.

**Decision**: Use `websearch_to_tsquery('english', :query)`.

**Rationale**:
- Handles natural language queries (implicit AND between words)
- Supports quoted phrases for exact matching
- Safe against injection (parameterized)
- Available in PostgreSQL 11+ (Neon supports this)

**Alternative Rejected**: `plainto_tsquery()` — less intuitive for multi-word queries. `to_tsquery()` — requires user to know tsquery syntax.

### D3: Access Check — Chapter Number vs is_premium

**Problem**: Spec says "chapters 1-3 free" (FR-012) but model uses `is_premium` boolean.

**Decision**: Use BOTH. Access is granted when `is_premium=False` OR `chapter.order <= 3`. The access check endpoint also validates against `is_premium` for premium-flagged content regardless of order.

**Rationale**: Defense in depth. Chapter order defines the free tier boundary; `is_premium` is an explicit override for any chapter.

### D4: Upgrade Prompt Data Source

**Problem**: Where to store tier pricing and benefits for upgrade prompts.

**Decision**: Python constant `TIER_CONFIG` dict in `access_service.py`.

**Rationale**: 4 static tiers with fixed pricing per constitution. No need for DB or env vars. Simple to test. Move to DB in Phase 2 if dynamic pricing needed.

### D5: Pagination Strategy

**Decision**: Offset-based pagination with `page` and `page_size` query parameters.

**Rationale**: Simplest approach for Phase 1 content volume (~200 chapters max). Returns `total_count` for frontend pagination controls. Cursor-based can be added later.

---

## Implementation Sequence (TDD)

### Phase 1: Setup & Migration

1. **Migration**: Create `006_search_access.py` Alembic migration
   - Add `searchable_content` TEXT column
   - Add `search_vector` tsvector column
   - Create GIN index
   - Create trigger function + trigger

2. **Model Update**: Modify `Chapter` model in `chapter.py`
   - Add `searchable_content` and `search_vector` mapped columns

### Phase 2: Schemas

3. **Search Schemas**: Create `src/schemas/search.py`
   - `SearchResult`, `SearchResponse` Pydantic models

4. **Access Schemas**: Create `src/schemas/access.py`
   - `AccessDecision`, `UpgradePrompt` Pydantic models

5. **Error Code**: Add `INVALID_QUERY` to `ErrorCode` enum

### Phase 3: Services (TDD — tests first)

6. **Search Service Tests** → **Search Service Implementation**
   - `SearchService.search()` with FTS query building
   - Input sanitization, pagination, filtering
   - Empty result handling

7. **Access Service Tests** → **Access Service Extension**
   - `get_access_decision()` method returning `AccessDecision`
   - `TIER_CONFIG` constant with upgrade prompts
   - User lookup, chapter lookup, tier comparison

### Phase 4: API Endpoints (TDD — tests first)

8. **Search API Contract Tests** → **Search Endpoint**
   - `GET /search` with query params validation
   - Response schema compliance
   - Pagination, filtering, empty results

9. **Access API Contract Tests** → **Access Endpoint**
   - `GET /access/check` with query params
   - 200 (granted/denied), 404 (user/chapter not found)
   - Upgrade prompt structure validation

10. **Integration Tests**
    - End-to-end search with real DB queries
    - Access check with various tier/chapter combinations

### Phase 5: Router Registration & Wiring

11. **Register Routes**: Add search + access routers to `api/router.py`

12. **Coverage Verification**: Run full test suite with `--cov-fail-under=80`

---

## Risk Analysis

| Risk | Impact | Mitigation |
|------|--------|------------|
| `searchable_content` column empty for existing chapters | Search returns no results | Populate via migration or data script; tests use fixtures with content |
| `websearch_to_tsquery()` not available on Neon | Search fails at runtime | Fallback to `plainto_tsquery()`; test in CI against real PostgreSQL |
| GIN index build time on large tables | Slow migration | CONCURRENTLY index creation in migration; acceptable for <1000 rows |

## Follow-ups

- **Data Population**: Need a workflow/script to populate `searchable_content` from R2 content for existing chapters
- **Content Type Filtering** (P3): User Story 4 requires content_type filter — depends on content having type metadata in DB
- **Access Middleware** (FR-018): Spec mentions middleware for all content endpoints — evaluate if needed beyond the standalone endpoint and existing chapter-level gating
