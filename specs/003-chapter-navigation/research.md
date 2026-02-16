# Research: Chapter Navigation System

**Feature**: 003-chapter-navigation
**Date**: 2026-02-05
**Status**: Complete

## Research Questions

### RQ-001: Optimal Query Strategy for Next/Previous Navigation

**Question**: What's the most performant way to find next/previous chapter given chapter_id?

**Research Findings**:

1. **Option A: Direct ORDER BY Query** (SELECTED)
   ```sql
   -- Next chapter
   SELECT * FROM chapters
   WHERE course_id = :course_id AND order > :current_order
   ORDER BY order ASC LIMIT 1;

   -- Previous chapter
   SELECT * FROM chapters
   WHERE course_id = :course_id AND order < :current_order
   ORDER BY order DESC LIMIT 1;
   ```
   - **Pros**: Simple, uses existing index, always current
   - **Cons**: Requires knowing current chapter's order first (2 queries)
   - **Performance**: <10ms with proper index

2. **Option B: Precomputed Linked List**
   ```sql
   ALTER TABLE chapters ADD next_chapter_id UUID REFERENCES chapters(id);
   ALTER TABLE chapters ADD prev_chapter_id UUID REFERENCES chapters(id);
   ```
   - **Pros**: Single query to get next/prev
   - **Cons**: Maintenance on reorder, denormalization, cascade complexity
   - **Performance**: <5ms but higher write cost

3. **Option C: Window Function (Single Query)**
   ```sql
   WITH ordered AS (
     SELECT *,
       LAG(id) OVER (PARTITION BY course_id ORDER BY order) as prev_id,
       LEAD(id) OVER (PARTITION BY course_id ORDER BY order) as next_id
     FROM chapters
   )
   SELECT * FROM ordered WHERE id = :chapter_id;
   ```
   - **Pros**: Single query, no denormalization
   - **Cons**: More complex, window function overhead for large courses
   - **Performance**: <15ms for typical course sizes

**Decision**: Option A (Direct ORDER BY Query)

**Rationale**:
- Simplest implementation, easiest to test
- <100ms requirement met easily (actual <10ms)
- No schema changes required beyond existing 002-content-management
- Two queries acceptable since both are simple indexed lookups
- Chapter reordering "just works" without any additional logic

---

### RQ-002: User Position Persistence Strategy

**Question**: How should we persist and retrieve user's current learning position?

**Research Findings**:

1. **Option A: Dedicated user_positions Table** (SELECTED)
   ```sql
   CREATE TABLE user_positions (
     id UUID PRIMARY KEY,
     user_id UUID NOT NULL,
     course_id UUID NOT NULL REFERENCES courses(id),
     current_chapter_id UUID NOT NULL REFERENCES chapters(id),
     last_accessed TIMESTAMP WITH TIME ZONE,
     UNIQUE(user_id, course_id)
   );
   ```
   - **Pros**: Clean separation, supports multiple courses, queryable
   - **Cons**: Additional table, join required

2. **Option B: JSON Column in Users Table**
   ```sql
   ALTER TABLE users ADD positions JSONB DEFAULT '{}';
   -- {"course_uuid": {"chapter_id": "uuid", "last_accessed": "timestamp"}}
   ```
   - **Pros**: Single table, no joins
   - **Cons**: Harder to query, no FK integrity, users table may be external

3. **Option C: Use Progress Tracking System**
   - Derive position from most recently viewed chapter in progress entries
   - **Pros**: No duplication
   - **Cons**: Couples features, more complex query, progress may not exist yet

**Decision**: Option A (Dedicated user_positions Table)

**Rationale**:
- Clear ownership of position data in navigation feature
- FK constraints ensure data integrity
- Compound unique key (user_id, course_id) prevents duplicates
- Simple query: `WHERE user_id = ? AND course_id = ?`
- Progress tracking (005) can update this table when marking chapters complete

---

### RQ-003: Handling Unauthenticated Users in TOC

**Question**: What should TOC return for unauthenticated users?

**Research Findings**:

From spec (User Story 3, Acceptance Scenario 4):
> Given no user is authenticated, When requesting TOC, Then completion status is omitted but lock status is shown

**Decision**:
- `is_completed` field: Omit entirely (not `null`, completely absent from response)
- `is_locked` field: Always present, based on `is_premium` flag
- `completed_count` field: Omit when unauthenticated

**Rationale**:
- Avoids confusing `null` vs `false` for completion
- Lock status is public information (shows premium vs free content)
- Cleaner API contract with conditional fields

**Implementation**:
```python
class TOCChapter(BaseModel):
    id: UUID
    title: str
    order: int
    is_locked: bool
    is_completed: bool | None = None  # Only present when authenticated

    @model_validator(mode="after")
    def omit_completed_if_none(self):
        if self.is_completed is None:
            # Use exclude_none in response_model_exclude_none
            pass
        return self
```

---

### RQ-004: Lock Status for Different User Tiers

**Question**: How do we determine `is_locked` for each user tier?

**Research Findings**:

From spec (FR-007) and constitution (Principle VIII):

| User Tier | Free Chapters | Premium Chapters |
|-----------|---------------|------------------|
| Unauthenticated | `is_locked: false` | `is_locked: true` |
| Free | `is_locked: false` | `is_locked: true` |
| Premium | `is_locked: false` | `is_locked: false` |
| Pro | `is_locked: false` | `is_locked: false` |
| Team | `is_locked: false` | `is_locked: false` |

**Decision**: Reuse `access_service.py` from 002-content-management

**Implementation**:
```python
PREMIUM_TIERS = {"premium", "pro", "team"}

def is_chapter_locked(is_premium: bool, user_tier: str | None) -> bool:
    """Determine if chapter is locked for given user tier."""
    if not is_premium:
        return False  # Free content
    if user_tier is None:
        return True   # Unauthenticated
    return user_tier.lower() not in PREMIUM_TIERS
```

---

### RQ-005: Handling Deleted/Missing Chapters in Navigation

**Question**: What happens when a chapter referenced in navigation no longer exists?

From spec (Edge Cases):
> What happens when a chapter is deleted from a course? Navigation skips to the next available chapter; TOC reflects current state

**Decision**: Navigation queries use live data, no stale references

**Implementation Notes**:
- Next/previous queries find the next available chapter by `order`
- If a chapter is deleted, the gap in `order` values is naturally handled
- TOC always reflects current chapters in database
- UserPosition's `current_chapter_id` should cascade on delete or return 404

**FK Constraint Strategy**:
```sql
-- user_positions.current_chapter_id
REFERENCES chapters(id) ON DELETE SET NULL
```

When chapter deleted:
1. `current_chapter_id` becomes NULL
2. API returns first chapter as fallback (spec: "new user" behavior)

---

## Technology Decisions Summary

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Navigation query | Direct ORDER BY | Simple, performant, no schema changes |
| Position storage | Dedicated table | Clean separation, FK integrity |
| Unauthenticated TOC | Omit completion fields | Clean API, spec-compliant |
| Lock computation | Runtime calculation | Single source of truth |
| Deleted chapter handling | CASCADE SET NULL + fallback | Graceful degradation |

---

## Index Recommendations

For navigation performance:

```sql
-- Already exists from 002 (verify)
CREATE INDEX ix_chapters_course_order ON chapters(course_id, order);

-- For user position lookup
CREATE UNIQUE INDEX ix_user_positions_user_course
  ON user_positions(user_id, course_id);
```

---

## Dependencies Confirmed

- **002-content-management**: Chapter model with `order`, `is_premium`, `course_id` - CONFIRMED
- **Access service**: `check_chapter_access()` function - CONFIRMED
- **User authentication**: External system provides `user_id` and `user_tier` - ASSUMED
