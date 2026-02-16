# Quickstart: Progress Tracking System

**Feature**: 005-progress-tracking
**Date**: 2026-02-05

## Prerequisites

- Feature 001 (Foundational Infrastructure) complete: FastAPI app, database, Base model, config
- Feature 002 (Content Management) models available: Course, Chapter
- Feature 004 (Rule-Based Quiz) table available: quiz_attempts
- PostgreSQL database running with existing tables

## New Files to Create

### Models (3 files)

```
backend/src/models/progress.py        # Progress + ProgressStatus enum
backend/src/models/streak.py           # Streak model
backend/src/models/achievement.py      # Achievement + UserAchievement + AchievementConditionType enum
```

### Schemas (1 file)

```
backend/src/schemas/progress.py        # All Pydantic request/response schemas
```

### Services (3 files)

```
backend/src/services/progress_service.py     # CRUD + aggregation queries
backend/src/services/streak_service.py       # Streak update logic
backend/src/services/achievement_service.py  # Achievement evaluation + awarding
```

### API (1 file)

```
backend/src/api/progress.py            # 6 endpoint handlers
```

### Tests (4 files)

```
backend/tests/contract/test_progress_contract.py    # Schema validation
backend/tests/integration/test_progress_api.py      # API endpoint tests
backend/tests/unit/test_progress_service.py         # Progress service tests
backend/tests/unit/test_streak_service.py           # Streak logic tests
backend/tests/unit/test_achievement_service.py      # Achievement rule tests
```

### Migrations (3 files)

```
backend/alembic/versions/xxx_create_progress.py
backend/alembic/versions/xxx_create_streaks.py
backend/alembic/versions/xxx_create_achievements.py
```

## Implementation Order (TDD)

Follow Red-Green-Refactor for each step.

### Step 1: Models + Migrations

1. Create `ProgressStatus` enum and `Progress` model
2. Create `Streak` model
3. Create `AchievementConditionType` enum, `Achievement` and `UserAchievement` models
4. Generate and run Alembic migrations
5. Register models in `models/__init__.py`

### Step 2: Pydantic Schemas

1. Create all request/response schemas in `schemas/progress.py`
2. Write contract tests validating schema shapes

### Step 3: Services (Unit Tests First)

For each service, write failing unit tests, then implement:

1. **streak_service.py**: `update_streak(streak, today)` — pure function, easy to test
2. **progress_service.py**: `upsert_progress()`, `get_overall_progress()`, `get_course_progress()`
3. **achievement_service.py**: `check_and_award_achievements()` — evaluates conditions

### Step 4: API Endpoints (Integration Tests First)

Write failing integration tests, then implement handlers:

1. `PUT /users/{user_id}/progress/{chapter_id}` — core write operation
2. `GET /users/{user_id}/progress` — overall summary
3. `GET /users/{user_id}/progress/{course_id}` — course detail
4. `GET /users/{user_id}/streak` — streak read
5. `GET /users/{user_id}/quiz-history` — query quiz_attempts
6. `GET /users/{user_id}/achievements` — earned + available

### Step 5: Seed Data

Insert predefined achievements into the database (migration or seed script).

## Key Patterns

### UPSERT for Progress Updates

```python
from sqlalchemy.dialects.postgresql import insert

stmt = insert(Progress).values(
    user_id=user_id,
    chapter_id=chapter_id,
    status=new_status,
    started_at=func.now(),
    last_accessed=func.now(),
).on_conflict_do_update(
    constraint="uq_progress_user_chapter",
    set_={
        "status": new_status,
        "completed_at": case(
            (new_status == "completed", func.now()),
            else_=Progress.completed_at,
        ),
        "last_accessed": func.now(),
        "updated_at": func.now(),
    },
)
```

### Streak Update (Pure Function)

```python
def update_streak(streak: Streak, today: date) -> Streak:
    if streak.last_activity_date == today:
        return streak
    if streak.last_activity_date == today - timedelta(days=1):
        streak.current_streak += 1
    else:
        streak.current_streak = 1
    streak.longest_streak = max(streak.longest_streak, streak.current_streak)
    streak.last_activity_date = today
    return streak
```

### DB-Level Aggregation

```python
# Overall progress — uses COUNT + FILTER at database level
result = await session.execute(
    select(
        Course.id,
        Course.title,
        func.count(Chapter.id).label("total_chapters"),
        func.count(Progress.id).filter(
            Progress.status == ProgressStatus.COMPLETED
        ).label("completed_chapters"),
    )
    .join(Chapter, Chapter.course_id == Course.id)
    .outerjoin(Progress, and_(
        Progress.chapter_id == Chapter.id,
        Progress.user_id == user_id,
    ))
    .where(Course.is_published == True)
    .group_by(Course.id, Course.title)
)
```

## Endpoint Registration

Add to `backend/src/api/router.py`:

```python
from src.api.progress import router as progress_router

api_router.include_router(progress_router, tags=["Progress"])
```

## Environment Variables

No new environment variables required. Uses existing database connection from Feature 001.

## Running Tests

```bash
cd backend

# Run all progress tests
pytest tests/ -k "progress or streak or achievement" -v

# Run with coverage
pytest tests/ -k "progress or streak or achievement" --cov=src --cov-report=html

# Run specific test types
pytest tests/unit/test_streak_service.py -v          # Streak logic
pytest tests/unit/test_achievement_service.py -v     # Achievement rules
pytest tests/integration/test_progress_api.py -v     # API endpoints
pytest tests/contract/test_progress_contract.py -v   # Schema validation
```
