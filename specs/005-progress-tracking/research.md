# Research: Progress Tracking System

**Feature**: 005-progress-tracking
**Date**: 2026-02-05
**Status**: Complete

## Research Tasks

### 1. Streak Calculation Algorithm

**Question**: How should consecutive-day streaks be calculated using UTC day boundaries?

**Decision**: Store `last_activity_date` as a UTC `DATE` (not datetime). On each activity event:
1. Get today's UTC date
2. Compare with `last_activity_date`
3. If same day: no streak change (already counted)
4. If yesterday: increment `current_streak` by 1
5. If older than yesterday: reset `current_streak` to 1
6. Update `longest_streak = MAX(longest_streak, current_streak)`
7. Update `last_activity_date = today`

**Rationale**:
- UTC date boundaries eliminate timezone ambiguity per FR-012
- Simple date comparison (no time math) reduces bug surface
- Denormalized storage avoids scanning activity history

**Alternatives Considered**:
- Activity log with window function: More accurate but O(N) query cost that grows unbounded
- Client-provided timezone: Adds complexity, inconsistency across devices
- Rolling 24-hour window: Penalizes users in some timezones, not intuitive

**Edge Cases Resolved**:
- User active at 23:59 UTC and 00:01 UTC: Counts as two days (correct, two UTC dates)
- User active only once in a day: Streak incremented once
- First-ever activity: Initialize current_streak=1, longest_streak=1

---

### 2. Achievement Rule Engine Design

**Question**: How should achievement conditions be evaluated deterministically?

**Decision**: Define achievements as static records in the database with a `condition_type` enum. Evaluation is a simple switch/match on condition type with a count query.

**Condition Types**:
```python
class AchievementConditionType(str, Enum):
    FIRST_CHAPTER_COMPLETED = "first_chapter_completed"    # chapters_completed >= 1
    COURSE_COMPLETED = "course_completed"                  # all chapters in a course done
    STREAK_MILESTONE = "streak_milestone"                  # streak >= threshold
    QUIZ_PASSED = "quiz_passed"                            # first quiz passed
    PERFECT_SCORE = "perfect_score"                        # 100% on any quiz
```

**Evaluation Logic**:
```python
def check_achievements(user_id, trigger_context):
    """Check and award achievements after a progress event."""
    # 1. Get user's unearned achievements
    # 2. For each, evaluate condition against current state
    # 3. Award if condition met (INSERT INTO user_achievements)
    # 4. Return newly awarded achievements
```

**Rationale**:
- Deterministic: Same state always produces same result (FR-024)
- Fast: Simple count queries (< 10ms each)
- Extensible: New condition types added by adding enum values and handlers
- No duplicates: UNIQUE constraint on (user_id, achievement_id) per FR-022

**Alternatives Considered**:
- Generic rules engine (e.g., JSON-defined rules): Over-engineered for 5-10 achievements
- Event-sourced achievements: Requires event infrastructure not in Phase 1
- Cron-based batch evaluation: Violates SC-006 (same-request requirement)

**Predefined Achievements (Phase 1)**:

| ID | Name | Condition | Threshold |
|----|------|-----------|-----------|
| first_steps | First Steps | first_chapter_completed | 1 chapter |
| bookworm | Bookworm | first_chapter_completed | 10 chapters |
| course_complete | Course Complete | course_completed | 1 course |
| quiz_whiz | Quiz Whiz | quiz_passed | 1 quiz |
| perfectionist | Perfectionist | perfect_score | 1 perfect quiz |
| streak_3 | Three Day Streak | streak_milestone | 3 days |
| streak_7 | Week Warrior | streak_milestone | 7 days |
| streak_30 | Monthly Master | streak_milestone | 30 days |

---

### 3. Progress Aggregation Query Patterns

**Question**: How to efficiently aggregate progress across courses with 1-1000+ chapters?

**Decision**: Use PostgreSQL aggregate functions at the database level. Never load all progress records into Python memory.

**Overall Progress Query Pattern**:
```sql
SELECT
    c.id AS course_id,
    c.title AS course_title,
    COUNT(ch.id) AS total_chapters,
    COUNT(p.id) FILTER (WHERE p.status = 'completed') AS completed_chapters,
    COUNT(p.id) FILTER (WHERE p.status = 'in_progress') AS in_progress_chapters
FROM courses c
JOIN chapters ch ON ch.course_id = c.id
LEFT JOIN progress p ON p.chapter_id = ch.id AND p.user_id = :user_id
WHERE c.is_published = true
GROUP BY c.id, c.title;
```

**Course-Specific Progress Query Pattern**:
```sql
SELECT
    ch.id AS chapter_id,
    ch.title,
    ch.order,
    COALESCE(p.status, 'not_started') AS status,
    p.started_at,
    p.completed_at,
    p.last_accessed
FROM chapters ch
LEFT JOIN progress p ON p.chapter_id = ch.id AND p.user_id = :user_id
WHERE ch.course_id = :course_id
ORDER BY ch.order;
```

**Rationale**:
- SC-004 requires handling 1-1000+ chapters: aggregation MUST happen at DB level
- LEFT JOIN ensures chapters without progress records show as "not_started"
- FILTER clause is PostgreSQL-native and efficient for conditional counting
- Index on progress(user_id, chapter_id) covers both query patterns

**Alternatives Considered**:
- Python-level aggregation: O(N) memory, fails at scale
- Materialized view: Premature optimization, adds refresh complexity
- Cached aggregation: Staleness risk, invalidation complexity

---

### 4. Concurrent Update Handling

**Question**: How should the system handle concurrent progress updates for the same chapter?

**Decision**: Use PostgreSQL UPSERT (`INSERT ... ON CONFLICT ... DO UPDATE`) for progress records. Last write wins, as stated in the spec edge cases.

**Upsert Pattern**:
```sql
INSERT INTO progress (user_id, chapter_id, status, started_at, last_accessed)
VALUES (:user_id, :chapter_id, :status, NOW(), NOW())
ON CONFLICT (user_id, chapter_id) DO UPDATE SET
    status = EXCLUDED.status,
    completed_at = CASE
        WHEN EXCLUDED.status = 'completed' AND progress.completed_at IS NULL
        THEN NOW()
        WHEN EXCLUDED.status = 'completed'
        THEN progress.completed_at  -- preserve first completion
        ELSE NULL
    END,
    last_accessed = NOW();
```

**Rationale**:
- Atomic operation: No race conditions between read-check-write
- Spec-aligned: "Last-write-wins with timestamp validation" per edge cases
- First completion preserved: `completed_at` only set on first completion per edge case
- Subsequent completions: Update `last_accessed` only

**Alternatives Considered**:
- Optimistic locking (version column): Adds retry complexity
- Pessimistic locking (SELECT FOR UPDATE): Reduces throughput
- Application-level check-then-write: Race condition vulnerable

---

### 5. Quiz History Retrieval Pattern

**Question**: How to efficiently retrieve quiz history with optional course filtering?

**Decision**: Query the existing `quiz_attempts` table with JOINs to `quizzes` and `chapters` for course filtering. Use cursor-based pagination for large histories.

**Query Pattern (with optional course filter)**:
```sql
SELECT
    qa.id,
    qa.quiz_id,
    q.title AS quiz_title,
    q.chapter_id,
    ch.course_id,
    qa.score,
    qa.passed,
    qa.created_at
FROM quiz_attempts qa
JOIN quizzes q ON q.id = qa.quiz_id
JOIN chapters ch ON ch.id = q.chapter_id
WHERE qa.user_id = :user_id
    AND (:course_id IS NULL OR ch.course_id = :course_id)
ORDER BY qa.created_at DESC
LIMIT :limit OFFSET :offset;
```

**Rationale**:
- Reuses existing `quiz_attempts` table (AD-003)
- Optional course filter using conditional WHERE clause
- Reverse chronological per FR-018
- Indexes on quiz_attempts(user_id) and quiz_attempts(created_at DESC) already planned in feature 004

**Performance**: With index, < 2s for 1000 attempts per SC-005.

---

## Summary of Technical Decisions

| Area | Decision | Key Rationale |
|------|----------|---------------|
| Streak storage | Denormalized in `streaks` table | O(1) read, updated atomically |
| Streak calculation | UTC DATE comparison | Timezone-agnostic, deterministic |
| Achievement evaluation | Inline with progress update | SC-006 same-request requirement |
| Achievement conditions | Enum-based with DB queries | Simple, deterministic, extensible |
| Progress aggregation | DB-level COUNT/SUM | Handles 1-1000+ chapters |
| Concurrent updates | PostgreSQL UPSERT | Atomic, last-write-wins |
| Quiz history | Query existing quiz_attempts | DRY, single source of truth |
| Progress write | UPSERT with ON CONFLICT | Idempotent, race-condition-free |
