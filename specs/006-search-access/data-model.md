# Data Model: Search and Access Control System

**Feature**: 006-search-access
**Date**: 2026-02-08

## Entity Changes

### Modified Entity: Chapter (existing table `chapters`)

**New Columns:**

| Column | Type | Nullable | Default | Purpose |
|--------|------|----------|---------|---------|
| `searchable_content` | `TEXT` | Yes | `NULL` | Plain-text excerpt of chapter content for FTS indexing |
| `search_vector` | `tsvector` | Yes | `NULL` | Pre-computed tsvector for full-text search |

**New Index:**

| Index | Type | Column(s) | Purpose |
|-------|------|-----------|---------|
| `ix_chapters_search_vector` | GIN | `search_vector` | Fast full-text search lookups |

**Database Trigger:**

```sql
-- Auto-update search_vector when title or searchable_content changes
CREATE OR REPLACE FUNCTION chapters_search_vector_update() RETURNS trigger AS $$
BEGIN
    NEW.search_vector :=
        setweight(to_tsvector('english', COALESCE(NEW.title, '')), 'A') ||
        setweight(to_tsvector('english', COALESCE(NEW.searchable_content, '')), 'B');
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER chapters_search_vector_trigger
    BEFORE INSERT OR UPDATE OF title, searchable_content
    ON chapters
    FOR EACH ROW
    EXECUTE FUNCTION chapters_search_vector_update();
```

**Weight Strategy:**
- **A weight** (highest): Chapter title — most relevant for keyword matching
- **B weight**: Searchable content excerpt — supporting context

### New Response Schema: SearchResult

```
SearchResult
├── chapter_id: UUID
├── chapter_title: str
├── course_id: UUID
├── course_title: str
├── content_snippet: str          # Highlighted snippet from ts_headline()
├── relevance_score: float        # From ts_rank()
├── chapter_order: int
├── is_premium: bool
```

### New Response Schema: SearchResponse

```
SearchResponse
├── query: str                    # Echo back the search query
├── results: list[SearchResult]   # Matching results
├── total_count: int              # Total matches (for pagination)
├── page: int                     # Current page number
├── page_size: int                # Items per page
├── message: str | None           # "No results found" message when empty
```

### New Response Schema: AccessDecision

```
AccessDecision
├── allowed: bool                 # Whether access is granted
├── user_tier: str                # User's current tier
├── chapter_id: UUID              # Checked chapter
├── chapter_title: str            # For display
├── required_tier: str | None     # Minimum tier needed (if denied)
├── upgrade_prompt: UpgradePrompt | None  # Present when denied
```

### New Response Schema: UpgradePrompt

```
UpgradePrompt
├── required_tier: str            # Tier needed for access
├── benefits: list[str]           # What user gains by upgrading
├── price: str                    # e.g., "$9.99/mo"
├── cta_text: str                 # Call-to-action text
```

## Relationships

```
Course 1───┤ Chapter
                │
                ├── search_vector (tsvector, GIN-indexed)
                ├── searchable_content (TEXT)
                │
User ─── subscription_tier ─── AccessService ───> AccessDecision
                                                      │
                                                      └── UpgradePrompt (if denied)
```

## Validation Rules

| Field | Rule | Source |
|-------|------|--------|
| Search query | Max 200 characters, trimmed | Spec edge case |
| Search query | Non-empty after trimming | FR-001 |
| page_size | 1-50, default 10 | FR-007 |
| page | >= 1, default 1 | FR-007 |
| user_id | Valid UUID format | FR-011 |
| chapter_id | Valid UUID, must exist in DB | FR-011 |
| course_id filter | Valid UUID if provided | FR-005 |
| chapter_id filter | Valid UUID if provided | FR-005 |
| content_type filter | One of: text, quiz, example | FR-005 (User Story 4) |

## State Transitions

This feature has no state transitions. Search is stateless (query → results). Access control is a stateless check (user_tier + chapter → decision).

## Migration Plan

**Migration file**: `006_search_access.py`

1. Add `searchable_content` TEXT column to `chapters` (nullable)
2. Add `search_vector` tsvector column to `chapters` (nullable)
3. Create GIN index on `search_vector`
4. Create trigger function `chapters_search_vector_update()`
5. Create trigger `chapters_search_vector_trigger`

**Rollback**: Drop trigger, function, index, and columns in reverse order.
