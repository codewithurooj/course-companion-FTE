# Research: Search and Access Control System

**Feature**: 006-search-access
**Date**: 2026-02-08
**Status**: Complete

## Research Task 1: PostgreSQL Full-Text Search Strategy

### Decision: Use `tsvector` column with GIN index on `chapters` table

### Rationale
- PostgreSQL's built-in full-text search (FTS) is mature, well-documented, and requires zero additional infrastructure
- `tsvector` + `tsquery` provides relevance ranking via `ts_rank()` out of the box
- GIN indexes provide fast lookups on tsvector columns
- Matches the Phase 1 "Zero-Backend-LLM" constraint — purely deterministic, no AI inference
- No external search engine (Elasticsearch, Meilisearch) needed, reducing ops complexity

### Alternatives Considered
1. **Elasticsearch**: Powerful but adds infrastructure complexity and cost; overkill for Phase 1
2. **PostgreSQL LIKE/ILIKE**: No relevance ranking, poor performance on large datasets
3. **pg_trgm (trigram)**: Good for fuzzy matching but spec explicitly excludes fuzzy matching; FTS is better for keyword search
4. **SQLAlchemy hybrid approach**: Using Python-side filtering defeats purpose of DB-level search

### Implementation Approach
- Add `search_vector` column of type `tsvector` to `chapters` table
- Create GIN index on `search_vector` for fast lookups
- Use DB trigger to auto-update `search_vector` when `title` changes
- For content stored in R2 (not in DB), index chapter title and any metadata stored in DB
- Use `ts_rank()` for relevance scoring
- Use `ts_headline()` for highlighted snippets with `<mark>` tags

### Key Consideration: Content Location
Chapter content is stored in Cloudflare R2 (not in the database). The `chapters` table only stores `title`, `content_path`, `order`, etc. This means:
- **Searchable in DB**: chapter title, order, course relationship
- **Not directly searchable**: full chapter content (stored in R2 as files)
- **Solution**: Add a `summary` or `searchable_text` column to chapters for indexing, OR index chapter titles + store a text excerpt in the DB for search purposes
- **Chosen approach**: Add `searchable_content` TEXT column to `chapters` table that stores a plain-text excerpt/summary of the chapter content for FTS indexing. This column is populated during content upload/update workflows.

## Research Task 2: Access Control Endpoint Design

### Decision: Standalone `GET /access/check` endpoint with query parameters

### Rationale
- Spec explicitly requires `GET /access/check` endpoint (FR-011)
- Existing `AccessService` already implements tier-based gating logic
- Need to extend it to return structured `AccessDecision` with `UpgradePrompt`
- Current implementation only raises `AccessDeniedError` — needs to return richer response

### Alternatives Considered
1. **Middleware-only approach**: Can't return structured upgrade prompts; too coarse
2. **POST endpoint**: GET is more appropriate since this is a read/query operation
3. **Embed in chapter endpoint**: Already done for content gating, but spec requires a standalone check endpoint

### Existing Code Gap Analysis
| What Exists | What's Needed |
|-------------|--------------|
| `AccessService.check_chapter_access()` | Returns bool/raises — needs `AccessDecision` response |
| `AccessDeniedError` with `required_tier` | Needs `UpgradePrompt` with benefits, pricing, CTA |
| `SubscriptionTier` enum | Already complete (FREE, PREMIUM, PRO, TEAM) |
| Header-based tier detection (`X-User-Tier`) | Need query-param based for standalone endpoint |
| `chapter.is_premium` boolean | Need chapter-number-based logic (FR-012: chapters 1-3 free) |

### Important Design Decision: is_premium vs chapter_number
The spec says "Free-tier users MUST have access to chapters 1-3 only" (FR-012). The current model uses `is_premium` boolean. These approaches should be **complementary**:
- `is_premium` flag on chapter model already exists and is used by `AccessService`
- Chapter number (order field) can ALSO determine free access
- The access check endpoint should use BOTH: `is_premium=False` OR `order <= 3` → free access

## Research Task 3: Upgrade Prompt Configuration

### Decision: Hardcoded tier config in a Python constant (no DB, no env vars for Phase 1)

### Rationale
- Tier pricing is defined in the constitution and spec ($0, $9.99, $19.99, $49.99)
- Pricing rarely changes and doesn't need DB storage for Phase 1
- A Python dict constant is simple, testable, and deterministic
- Can be moved to DB config in Phase 2+ if needed

### Alternatives Considered
1. **Database table**: Overkill for 4 static tiers; adds migration complexity
2. **Environment variables**: Pricing is structured data (benefits list) — env vars are poor fit
3. **JSON config file**: Adds file I/O; Python dict is simpler

### Tier Configuration Structure
```python
TIER_CONFIG = {
    "premium": {
        "price": "$9.99/mo",
        "benefits": [
            "Access to all chapters",
            "All quizzes with progress tracking",
            "Full course navigation"
        ],
        "cta_text": "Upgrade to Premium"
    },
    "pro": {
        "price": "$19.99/mo",
        "benefits": [
            "Everything in Premium",
            "Adaptive Learning Path",
            "LLM-Powered Assessments"
        ],
        "cta_text": "Upgrade to Pro"
    },
    "team": {
        "price": "$49.99/mo",
        "benefits": [
            "Everything in Pro",
            "Team Analytics",
            "Multiple seats"
        ],
        "cta_text": "Upgrade to Team"
    }
}
```

## Research Task 4: Search Input Sanitization

### Decision: Use SQLAlchemy's parameterized queries + input length truncation

### Rationale
- SQLAlchemy's `text()` with bound parameters prevents SQL injection by design
- PostgreSQL's `plainto_tsquery()` safely converts user input to a tsquery without special syntax
- Truncate input to 200 characters (per spec edge case)
- Strip/escape any remaining special characters before passing to `plainto_tsquery()`

### Alternatives Considered
1. **Manual regex sanitization**: Error-prone, hard to maintain
2. **`to_tsquery()` with raw input**: Requires proper tsquery syntax from user — too fragile
3. **`websearch_to_tsquery()`**: PostgreSQL 11+ function that handles natural language queries well — good alternative to `plainto_tsquery()`

### Chosen Function: `websearch_to_tsquery()`
- Handles multi-word queries naturally (implicit AND)
- Supports quoted phrases
- More intuitive for end users than `plainto_tsquery()`
- Available in PostgreSQL 11+ (Neon/Supabase supports this)

## Research Task 5: Search Result Highlighting

### Decision: Use PostgreSQL `ts_headline()` for server-side highlighting

### Rationale
- Spec requires `<mark>` tags around matched terms (FR-004)
- `ts_headline()` natively supports custom start/stop tags
- Can configure snippet length and fragment count
- Runs in the DB query — no Python post-processing needed

### Configuration
```sql
ts_headline(
    'english',
    content_text,
    query,
    'StartSel=<mark>, StopSel=</mark>, MaxWords=35, MinWords=15, MaxFragments=3'
)
```

## Research Task 6: Pagination Strategy

### Decision: Offset-based pagination with page/page_size parameters

### Rationale
- Spec requires "configurable page size (default: 10, max: 50)" (FR-007)
- Offset-based is simplest for Phase 1; cursor-based can be added in Phase 2 if needed
- Returns total count for UI pagination controls

### Alternatives Considered
1. **Cursor-based**: Better for large datasets but adds complexity; not needed for Phase 1 content volume
2. **Keyset pagination**: Same as cursor-based; overkill here

## Summary of Decisions

| Decision | Choice | Key Reason |
|----------|--------|------------|
| Search engine | PostgreSQL FTS (tsvector + GIN) | Zero additional infrastructure |
| Query parser | `websearch_to_tsquery()` | Natural language input handling |
| Highlighting | `ts_headline()` with `<mark>` tags | Server-side, spec-compliant |
| Content indexing | New `searchable_content` TEXT column | Chapter content is in R2, not DB |
| Access check endpoint | `GET /access/check?user_id=&chapter_id=` | Per spec FR-011 |
| Upgrade prompt source | Python constant dict | Simple, testable, deterministic |
| Pagination | Offset-based (page, page_size) | Simplest for Phase 1 |
| Input sanitization | Parameterized queries + truncation | SQLAlchemy built-in safety |
