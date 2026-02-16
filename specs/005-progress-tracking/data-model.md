# Data Model: Progress Tracking System

**Feature**: 005-progress-tracking
**Date**: 2026-02-05
**Status**: Complete

## Entity Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    Progress Tracking Data Model                              │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│   ┌──────────┐                                                              │
│   │   User   │─────┬──────────────────┬──────────────────┐                  │
│   └──────────┘     │                  │                  │                  │
│                    ▼                  ▼                  ▼                  │
│   ┌──────────────────┐  ┌──────────────┐  ┌──────────────────┐            │
│   │    Progress      │  │    Streak    │  │ UserAchievement  │            │
│   │ (user x chapter) │  │  (per user)  │  │  (user x badge)  │            │
│   └────────┬─────────┘  └──────────────┘  └────────┬─────────┘            │
│            │                                        │                       │
│            ▼                                        ▼                       │
│   ┌──────────────┐                        ┌──────────────┐                 │
│   │   Chapter    │                        │  Achievement │                 │
│   │  (from 002)  │                        │  (catalog)   │                 │
│   └──────────────┘                        └──────────────┘                 │
│                                                                              │
│   QuizAttempt (from 004) — queried for quiz history, not duplicated         │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Entity: Progress (New)

Represents a user's status on a specific chapter. Core entity for tracking completion.

### Schema

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUID | PK, auto-gen | Unique identifier |
| `user_id` | UUID | FK (users.id), Not Null | Learner |
| `chapter_id` | UUID | FK (chapters.id), Not Null | Chapter being tracked |
| `status` | Enum | Not Null, Default: 'not_started' | Progress status |
| `started_at` | DateTime | Nullable | When user first engaged |
| `completed_at` | DateTime | Nullable | When user first completed |
| `last_accessed` | DateTime | Auto-update | Most recent interaction |
| `created_at` | DateTime | Auto-gen | Record creation time |
| `updated_at` | DateTime | Auto-update | Last modification time |

### Progress Status Enum

```python
from enum import Enum

class ProgressStatus(str, Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
```

### SQLAlchemy Model

```python
from sqlalchemy import String, ForeignKey, UniqueConstraint, Enum as SQLEnum, DateTime
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from uuid import UUID
from datetime import datetime

class Progress(Base):
    __tablename__ = "progress"

    user_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    chapter_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("chapters.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    status: Mapped[ProgressStatus] = mapped_column(
        SQLEnum(ProgressStatus),
        nullable=False,
        default=ProgressStatus.NOT_STARTED
    )
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    last_accessed: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )

    # Relationships
    user: Mapped["User"] = relationship()
    chapter: Mapped["Chapter"] = relationship()

    # Constraints
    __table_args__ = (
        UniqueConstraint("user_id", "chapter_id", name="uq_progress_user_chapter"),
    )
```

### Validation Rules

- User ID: Must reference existing user
- Chapter ID: Must reference existing chapter (FR-009)
- Status: Must be valid enum value
- started_at: Set when status first changes from not_started
- completed_at: Set only when status becomes "completed" (FR-003); preserved on re-completion
- last_accessed: Updated on every progress change (FR-011)
- Bidirectional transitions allowed (FR-010)

---

## Entity: Streak (New)

Represents a user's activity consistency. Denormalized for O(1) reads.

### Schema

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUID | PK, auto-gen | Unique identifier |
| `user_id` | UUID | FK (users.id), Unique | One streak record per user |
| `current_streak` | Integer | Not Null, Default: 0 | Current consecutive days |
| `longest_streak` | Integer | Not Null, Default: 0 | All-time best streak |
| `last_activity_date` | Date | Nullable | Last active UTC date |
| `created_at` | DateTime | Auto-gen | Record creation time |
| `updated_at` | DateTime | Auto-update | Last modification time |

### SQLAlchemy Model

```python
from sqlalchemy import Integer, Date, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from uuid import UUID
from datetime import date

class Streak(Base):
    __tablename__ = "streaks"

    user_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True
    )
    current_streak: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0
    )
    longest_streak: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0
    )
    last_activity_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True
    )

    # Relationships
    user: Mapped["User"] = relationship()
```

### Streak Update Logic

```python
from datetime import date, timedelta

def update_streak(streak: Streak, today: date) -> Streak:
    """Update streak based on today's UTC date.

    Rules (FR-012 through FR-015):
    - Same day: No change (already counted)
    - Yesterday: Increment current_streak
    - Older: Reset current_streak to 1
    - Always update longest_streak if current exceeds it
    """
    if streak.last_activity_date == today:
        return streak  # Already counted today

    if streak.last_activity_date == today - timedelta(days=1):
        streak.current_streak += 1
    else:
        streak.current_streak = 1

    streak.longest_streak = max(streak.longest_streak, streak.current_streak)
    streak.last_activity_date = today
    return streak
```

### Validation Rules

- User ID: Must reference existing user, unique (one streak per user)
- current_streak: Non-negative integer
- longest_streak: Non-negative integer, always >= current_streak
- last_activity_date: UTC date, nullable (null = never active)

---

## Entity: Achievement (New)

Represents a catalog of unlockable badges/milestones. Seeded data, not user-created.

### Schema

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | String(50) | PK | Unique slug identifier |
| `name` | String(100) | Not Null | Display name |
| `description` | String(500) | Not Null | What this achievement represents |
| `icon` | String(100) | Nullable | Emoji or icon identifier |
| `condition_type` | Enum | Not Null | How to evaluate eligibility |
| `condition_threshold` | Integer | Not Null, Default: 1 | Numeric threshold for condition |
| `created_at` | DateTime | Auto-gen | Record creation time |

### Achievement Condition Enum

```python
from enum import Enum

class AchievementConditionType(str, Enum):
    FIRST_CHAPTER_COMPLETED = "first_chapter_completed"
    COURSE_COMPLETED = "course_completed"
    STREAK_MILESTONE = "streak_milestone"
    QUIZ_PASSED = "quiz_passed"
    PERFECT_SCORE = "perfect_score"
```

### SQLAlchemy Model

```python
from sqlalchemy import String, Integer, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column

class Achievement(Base):
    __tablename__ = "achievements"

    # Override UUID PK with string slug PK
    id: Mapped[str] = mapped_column(
        String(50),
        primary_key=True
    )
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )
    description: Mapped[str] = mapped_column(
        String(500),
        nullable=False
    )
    icon: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )
    condition_type: Mapped[AchievementConditionType] = mapped_column(
        SQLEnum(AchievementConditionType),
        nullable=False
    )
    condition_threshold: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1
    )
```

**Note**: Achievement uses a string PK (slug) instead of UUID since these are predefined catalog entries, not user-generated. The `created_at` and `updated_at` from Base are inherited but `updated_at` is not meaningful for seed data.

### Seed Data

```python
SEED_ACHIEVEMENTS = [
    {
        "id": "first_steps",
        "name": "First Steps",
        "description": "Complete your first chapter",
        "icon": "footprints",
        "condition_type": "first_chapter_completed",
        "condition_threshold": 1,
    },
    {
        "id": "bookworm",
        "name": "Bookworm",
        "description": "Complete 10 chapters",
        "icon": "books",
        "condition_type": "first_chapter_completed",
        "condition_threshold": 10,
    },
    {
        "id": "course_complete",
        "name": "Course Complete",
        "description": "Complete all chapters in a course",
        "icon": "trophy",
        "condition_type": "course_completed",
        "condition_threshold": 1,
    },
    {
        "id": "quiz_whiz",
        "name": "Quiz Whiz",
        "description": "Pass your first quiz",
        "icon": "brain",
        "condition_type": "quiz_passed",
        "condition_threshold": 1,
    },
    {
        "id": "perfectionist",
        "name": "Perfectionist",
        "description": "Score 100% on any quiz",
        "icon": "star",
        "condition_type": "perfect_score",
        "condition_threshold": 1,
    },
    {
        "id": "streak_3",
        "name": "Three Day Streak",
        "description": "Study for 3 consecutive days",
        "icon": "fire",
        "condition_type": "streak_milestone",
        "condition_threshold": 3,
    },
    {
        "id": "streak_7",
        "name": "Week Warrior",
        "description": "Study for 7 consecutive days",
        "icon": "fire",
        "condition_type": "streak_milestone",
        "condition_threshold": 7,
    },
    {
        "id": "streak_30",
        "name": "Monthly Master",
        "description": "Study for 30 consecutive days",
        "icon": "fire",
        "condition_type": "streak_milestone",
        "condition_threshold": 30,
    },
]
```

---

## Entity: UserAchievement (New)

Join table representing an earned achievement for a specific user.

### Schema

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUID | PK, auto-gen | Unique identifier |
| `user_id` | UUID | FK (users.id), Not Null | Who earned it |
| `achievement_id` | String(50) | FK (achievements.id), Not Null | What was earned |
| `earned_at` | DateTime | Not Null | When it was earned |
| `created_at` | DateTime | Auto-gen | Record creation time |
| `updated_at` | DateTime | Auto-update | Last modification time |

### SQLAlchemy Model

```python
from sqlalchemy import String, ForeignKey, UniqueConstraint, DateTime
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from uuid import UUID
from datetime import datetime
from sqlalchemy import func

class UserAchievement(Base):
    __tablename__ = "user_achievements"

    user_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    achievement_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("achievements.id", ondelete="CASCADE"),
        nullable=False
    )
    earned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    # Relationships
    user: Mapped["User"] = relationship()
    achievement: Mapped["Achievement"] = relationship()

    # Constraints
    __table_args__ = (
        UniqueConstraint(
            "user_id", "achievement_id",
            name="uq_user_achievement"
        ),
    )
```

### Validation Rules

- user_id + achievement_id: Unique pair (FR-022: no duplicates)
- earned_at: UTC timestamp, set automatically on award

---

## Pydantic API Schemas

### Progress Update (PUT Request)

```python
from pydantic import BaseModel, Field

class ProgressUpdateRequest(BaseModel):
    """Request to update chapter progress status."""
    status: ProgressStatus = Field(
        ...,
        description="New status for the chapter"
    )
```

### Progress Update (PUT Response)

```python
class ProgressUpdateResponse(BaseModel):
    """Response after updating chapter progress."""
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID
    chapter_id: UUID
    status: str
    started_at: datetime | None
    completed_at: datetime | None
    last_accessed: datetime
    newly_awarded_achievements: list["AchievementResponse"] = []
```

### Overall Progress Summary (GET Response)

```python
class CourseProgressSummary(BaseModel):
    """Progress summary for a single course."""
    course_id: UUID
    course_title: str
    total_chapters: int
    completed_chapters: int
    in_progress_chapters: int
    completion_percentage: float = Field(
        ..., ge=0, le=100,
        description="Rounded to one decimal place"
    )

class OverallProgressResponse(BaseModel):
    """User's complete progress summary across all courses."""
    user_id: UUID
    total_courses: int
    courses_in_progress: int
    courses_completed: int
    total_chapters_completed: int
    overall_completion_percentage: float = Field(
        ..., ge=0, le=100,
        description="Rounded to one decimal place"
    )
    courses: list[CourseProgressSummary]
```

### Course-Specific Progress (GET Response)

```python
class ChapterProgressItem(BaseModel):
    """Progress status for a single chapter."""
    chapter_id: UUID
    title: str
    order: int
    status: str  # "not_started", "in_progress", "completed"
    started_at: datetime | None
    completed_at: datetime | None
    last_accessed: datetime | None

class CourseProgressResponse(BaseModel):
    """Detailed chapter-by-chapter progress for a course."""
    user_id: UUID
    course_id: UUID
    course_title: str
    total_chapters: int
    completed_chapters: int
    completion_percentage: float = Field(..., ge=0, le=100)
    chapters: list[ChapterProgressItem]
```

### Streak (GET Response)

```python
class StreakResponse(BaseModel):
    """User's streak information."""
    user_id: UUID
    current_streak: int = Field(..., ge=0)
    longest_streak: int = Field(..., ge=0)
    last_activity_date: date | None
```

### Quiz History (GET Response)

```python
class QuizHistoryItem(BaseModel):
    """Single quiz attempt in history."""
    model_config = ConfigDict(from_attributes=True)

    attempt_id: UUID
    quiz_id: UUID
    quiz_title: str
    chapter_id: UUID
    course_id: UUID
    score: int = Field(..., ge=0, le=100)
    passed: bool
    attempted_at: datetime

class QuizHistoryResponse(BaseModel):
    """User's quiz attempt history."""
    user_id: UUID
    total_attempts: int
    attempts: list[QuizHistoryItem]
```

### Achievement (GET Response)

```python
class AchievementResponse(BaseModel):
    """An achievement (earned or available)."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: str
    icon: str | None
    earned: bool
    earned_at: datetime | None

class AchievementsResponse(BaseModel):
    """All achievements for a user."""
    user_id: UUID
    earned_count: int
    total_available: int
    achievements: list[AchievementResponse]
```

---

## Database Migrations

### Migration: Create progress table

```python
# alembic/versions/xxx_create_progress.py

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

def upgrade():
    # Create progress status enum
    progress_status = postgresql.ENUM(
        'not_started', 'in_progress', 'completed',
        name='progressstatus',
        create_type=True
    )
    progress_status.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "progress",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("chapter_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("status", progress_status, nullable=False,
                  server_default="not_started"),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_accessed", sa.DateTime(timezone=True),
                  server_default=sa.func.now()),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["chapter_id"], ["chapters.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", "chapter_id", name="uq_progress_user_chapter"),
    )

    op.create_index("ix_progress_user_id", "progress", ["user_id"])
    op.create_index("ix_progress_chapter_id", "progress", ["chapter_id"])
    op.create_index("ix_progress_user_chapter", "progress",
                    ["user_id", "chapter_id"])

def downgrade():
    op.drop_table("progress")
    sa.Enum(name='progressstatus').drop(op.get_bind(), checkfirst=True)
```

### Migration: Create streaks table

```python
# alembic/versions/xxx_create_streaks.py

def upgrade():
    op.create_table(
        "streaks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), unique=True,
                  nullable=False),
        sa.Column("current_streak", sa.Integer(), nullable=False,
                  server_default="0"),
        sa.Column("longest_streak", sa.Integer(), nullable=False,
                  server_default="0"),
        sa.Column("last_activity_date", sa.Date(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
    )

    op.create_index("ix_streaks_user_id", "streaks", ["user_id"], unique=True)

def downgrade():
    op.drop_table("streaks")
```

### Migration: Create achievements tables

```python
# alembic/versions/xxx_create_achievements.py

def upgrade():
    # Create condition type enum
    condition_type = postgresql.ENUM(
        'first_chapter_completed', 'course_completed',
        'streak_milestone', 'quiz_passed', 'perfect_score',
        name='achievementconditiontype',
        create_type=True
    )
    condition_type.create(op.get_bind(), checkfirst=True)

    # Achievements catalog table
    op.create_table(
        "achievements",
        sa.Column("id", sa.String(50), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("description", sa.String(500), nullable=False),
        sa.Column("icon", sa.String(100), nullable=True),
        sa.Column("condition_type", condition_type, nullable=False),
        sa.Column("condition_threshold", sa.Integer(), nullable=False,
                  server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now()),
    )

    # User achievements join table
    op.create_table(
        "user_achievements",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("achievement_id", sa.String(50), nullable=False),
        sa.Column("earned_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["achievement_id"], ["achievements.id"],
                                ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", "achievement_id",
                            name="uq_user_achievement"),
    )

    op.create_index("ix_user_achievements_user_id", "user_achievements",
                    ["user_id"])

def downgrade():
    op.drop_table("user_achievements")
    op.drop_table("achievements")
    sa.Enum(name='achievementconditiontype').drop(op.get_bind(), checkfirst=True)
```

---

## Indexes Summary

| Table | Index | Columns | Type | Rationale |
|-------|-------|---------|------|-----------|
| progress | ix_progress_user_id | user_id | BTREE | Overall progress query |
| progress | ix_progress_chapter_id | chapter_id | BTREE | Chapter lookups |
| progress | ix_progress_user_chapter | (user_id, chapter_id) | BTREE | Composite lookup for upsert |
| progress | uq_progress_user_chapter | (user_id, chapter_id) | UNIQUE | One record per user+chapter |
| streaks | ix_streaks_user_id | user_id | UNIQUE | One streak per user |
| user_achievements | ix_user_achievements_user_id | user_id | BTREE | User achievements query |
| user_achievements | uq_user_achievement | (user_id, achievement_id) | UNIQUE | No duplicate awards |

---

## Entity Relationships Summary

| Relationship | Type | Cascade | Description |
|--------------|------|---------|-------------|
| User → Progress | 1:N | DELETE | User has progress on many chapters |
| Chapter → Progress | 1:N | DELETE | Chapter tracked by many users |
| User → Streak | 1:1 | DELETE | One streak record per user |
| User → UserAchievement | 1:N | DELETE | User earns many achievements |
| Achievement → UserAchievement | 1:N | DELETE | Achievement earned by many users |

**Cross-feature References** (read-only):
| Relationship | Source Feature | Description |
|--------------|----------------|-------------|
| Progress → Chapter | 002 | Chapter entity for join queries |
| Chapter → Course | 002 | Course aggregation |
| QuizAttempt (query only) | 004 | Quiz history endpoint reads existing data |

---

## Example Data

### Sample Progress Record

```json
{
    "id": "aa0e8400-e29b-41d4-a716-446655440010",
    "user_id": "880e8400-e29b-41d4-a716-446655440003",
    "chapter_id": "660e8400-e29b-41d4-a716-446655440001",
    "status": "completed",
    "started_at": "2026-02-04T09:00:00Z",
    "completed_at": "2026-02-04T10:30:00Z",
    "last_accessed": "2026-02-05T08:00:00Z"
}
```

### Sample Streak Record

```json
{
    "id": "bb0e8400-e29b-41d4-a716-446655440020",
    "user_id": "880e8400-e29b-41d4-a716-446655440003",
    "current_streak": 7,
    "longest_streak": 15,
    "last_activity_date": "2026-02-05"
}
```

### Sample Achievement Award

```json
{
    "id": "cc0e8400-e29b-41d4-a716-446655440030",
    "user_id": "880e8400-e29b-41d4-a716-446655440003",
    "achievement_id": "first_steps",
    "earned_at": "2026-02-04T10:30:00Z"
}
```
