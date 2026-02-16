# Quickstart: Search and Access Control System

**Feature**: 006-search-access
**Date**: 2026-02-08

## Prerequisites

- Python 3.11+
- PostgreSQL 14+ (with full-text search support)
- Existing backend setup from `001-foundational-infrastructure`
- All previous migrations applied

## Setup Steps

### 1. Switch to Feature Branch

```bash
git checkout 006-search-access
```

### 2. Install Dependencies

No new dependencies required. All needed packages are already in `requirements.txt`:
- `sqlalchemy` (tsvector support via `from sqlalchemy import Column, Index`)
- `asyncpg` (PostgreSQL driver with FTS support)
- `fastapi` (API framework)

### 3. Run Migration

```bash
cd backend
alembic upgrade head
```

This applies migration `006_search_access.py` which:
- Adds `searchable_content` TEXT column to `chapters`
- Adds `search_vector` tsvector column to `chapters`
- Creates GIN index `ix_chapters_search_vector`
- Creates trigger for auto-updating `search_vector`

### 4. Run Tests

```bash
# All tests
cd backend
pytest

# Only search & access tests
pytest tests/unit/test_search_service.py
pytest tests/unit/test_access_service.py
pytest tests/integration/test_search_api.py
pytest tests/integration/test_access_api.py
pytest tests/contract/test_search_contracts.py
pytest tests/contract/test_access_contracts.py

# With coverage
pytest --cov=src --cov-report=html --cov-fail-under=80
```

## New Endpoints

### Search: `GET /search`

```bash
# Basic search
curl "http://localhost:8000/search?q=variables"

# With course filter
curl "http://localhost:8000/search?q=variables&course_id=<uuid>"

# With pagination
curl "http://localhost:8000/search?q=python&page=2&page_size=5"
```

### Access Check: `GET /access/check`

```bash
# Check access for a user + chapter
curl "http://localhost:8000/access/check?user_id=<uuid>&chapter_id=<uuid>"
```

## New Files

### Source Code
| File | Purpose |
|------|---------|
| `src/api/search.py` | Search endpoint |
| `src/api/access.py` | Access check endpoint |
| `src/services/search_service.py` | Full-text search logic |
| `src/schemas/search.py` | Search request/response schemas |
| `src/schemas/access.py` | Access decision schemas |

### Tests
| File | Purpose |
|------|---------|
| `tests/contract/test_search_contracts.py` | Search API schema validation |
| `tests/contract/test_access_contracts.py` | Access API schema validation |
| `tests/integration/test_search_api.py` | Search endpoint integration tests |
| `tests/integration/test_access_api.py` | Access endpoint integration tests |
| `tests/unit/test_search_service.py` | Search service unit tests |
| `tests/unit/test_access_service.py` | Extended access service unit tests |

### Migration
| File | Purpose |
|------|---------|
| `alembic/versions/006_search_access.py` | DB migration for search columns + index |

## Architecture Notes

- **Zero LLM calls**: Search uses PostgreSQL FTS only; access uses rule-based logic
- **Existing code reuse**: Extends `AccessService` with upgrade prompt support
- **Singleton pattern**: New `SearchService` follows existing singleton pattern
- **Header compatibility**: Access check endpoint also supports `X-User-Tier` header as fallback
