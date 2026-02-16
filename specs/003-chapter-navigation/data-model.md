# Data Model: Chapter Navigation System

**Feature**: 003-chapter-navigation
**Date**: 2026-02-05
**Status**: Complete

## Entity Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    Chapter Navigation Data Model                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│   ┌──────────────┐     ┌──────────────┐                                     │
│   │    Course    │────▶│   Chapter    │──┐                                  │
│   │   (from 002) │     │   (from 002) │  │                                  │
│   └──────────────┘     └──────────────┘  │                                  │
│                              │           │                                  │
│                              │ order     │ is_premium                       │
│                              ▼           ▼                                  │
│                     ┌─────────────────────────────┐                         │
│                     │    Navigation Service       │                         │
│                     │  - get_next_chapter()       │                         │
│                     │  - get_previous_chapter()   │                         │
│                     │  - get_toc()                │                         │
│                     └─────────────────────────────┘                         │
│                              │                                              │
│                              ▼                                              │
│   ┌──────────────────────────────────────────────┐                          │
│   │           UserPosition (NEW)                  │                          │
│   │   Tracks user's current chapter per course   │                          │
│   └──────────────────────────────────────────────┘                          │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Entity: UserPosition (New)

Tracks a user's current learning position within a course. One record per user per course.

### Schema

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUID | PK, auto-gen | Unique identifier |
| `user_id` | UUID | Not Null, Indexed | User identifier (external system) |
| `course_id` | UUID | FK (courses.id), Not Null | Course being tracked |
| `current_chapter_id` | UUID | FK (chapters.id), Nullable | Current chapter (NULL if deleted) |
| `last_accessed` | DateTime | Not Null | Last time user accessed this course |
| `created_at` | DateTime | Auto-gen | Record creation time |
| `updated_at` | DateTime | Auto-update | Last modification time |

### SQLAlchemy Model

```python
from sqlalchemy import DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from datetime import datetime
from uuid import UUID

from .base import Base


class UserPosition(Base):
    """Tracks user's current learning position in a course."""
    __tablename__ = "user_positions"

    user_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=False,
        index=True
    )
    course_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("courses.id", ondelete="CASCADE"),
        nullable=False
    )
    current_chapter_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("chapters.id", ondelete="SET NULL"),
        nullable=True
    )
    last_accessed: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.utcnow
    )

    # Relationships
    course: Mapped["Course"] = relationship()
    current_chapter: Mapped["Chapter | None"] = relationship()

    # Constraints
    __table_args__ = (
        UniqueConstraint("user_id", "course_id", name="uq_user_course_position"),
    )
```

### Pydantic Schema

```python
from pydantic import BaseModel, ConfigDict
from uuid import UUID
from datetime import datetime


class UserPositionResponse(BaseModel):
    """Response for current chapter endpoint."""
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID
    course_id: UUID
    current_chapter: "ChapterMetadata | None"
    last_accessed: datetime
```

---

## Response Schemas: Navigation

### ChapterMetadata

Lightweight chapter information used in all navigation responses. Does NOT include full content.

```python
from pydantic import BaseModel, ConfigDict
from uuid import UUID


class ChapterMetadata(BaseModel):
    """Lightweight chapter info for navigation (FR-006)."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    order: int
    is_locked: bool  # Computed based on user tier + is_premium

    @classmethod
    def from_chapter(cls, chapter: "Chapter", user_tier: str | None) -> "ChapterMetadata":
        """Factory method to compute is_locked."""
        return cls(
            id=chapter.id,
            title=chapter.title,
            order=chapter.order,
            is_locked=compute_is_locked(chapter.is_premium, user_tier)
        )
```

### NavigationResponse

Response for next/previous chapter endpoints.

```python
class NavigationResponse(BaseModel):
    """Response for /chapters/{id}/next and /chapters/{id}/previous (FR-009)."""
    current_chapter: ChapterMetadata
    next_chapter: ChapterMetadata | None = None  # None if last chapter
    previous_chapter: ChapterMetadata | None = None  # None if first chapter
```

### NextChapterResponse

Simplified response for just next chapter.

```python
class NextChapterResponse(BaseModel):
    """Response for GET /chapters/{chapter_id}/next."""
    chapter: ChapterMetadata | None  # None if no next chapter
    message: str | None = None  # "No next chapter" when at end
```

### PreviousChapterResponse

Simplified response for just previous chapter.

```python
class PreviousChapterResponse(BaseModel):
    """Response for GET /chapters/{chapter_id}/previous."""
    chapter: ChapterMetadata | None  # None if no previous chapter
    message: str | None = None  # "No previous chapter" when at start
```

---

## Response Schemas: Table of Contents

### TOCChapter

Chapter info with optional completion status.

```python
from pydantic import BaseModel, ConfigDict, model_serializer
from uuid import UUID
from typing import Any


class TOCChapter(BaseModel):
    """Chapter entry in table of contents (FR-003, FR-008)."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    order: int
    is_locked: bool
    is_completed: bool | None = None  # Only present when authenticated

    @model_serializer
    def serialize_model(self) -> dict[str, Any]:
        """Exclude is_completed when None (unauthenticated)."""
        data = {
            "id": str(self.id),
            "title": self.title,
            "order": self.order,
            "is_locked": self.is_locked,
        }
        if self.is_completed is not None:
            data["is_completed"] = self.is_completed
        return data
```

### TableOfContentsResponse

Full TOC response for a course.

```python
class TableOfContentsResponse(BaseModel):
    """Response for GET /courses/{course_id}/toc (FR-003)."""
    course_id: UUID
    course_title: str
    chapters: list[TOCChapter]
    total_chapters: int
    completed_count: int | None = None  # Only present when authenticated

    @model_serializer
    def serialize_model(self) -> dict[str, Any]:
        """Exclude completed_count when None (unauthenticated)."""
        data = {
            "course_id": str(self.course_id),
            "course_title": self.course_title,
            "chapters": [ch.model_dump() for ch in self.chapters],
            "total_chapters": self.total_chapters,
        }
        if self.completed_count is not None:
            data["completed_count"] = self.completed_count
        return data
```

---

## Response Schemas: Current Chapter

### CurrentChapterResponse

Response for user's current position.

```python
class CurrentChapterResponse(BaseModel):
    """Response for GET /users/{user_id}/current-chapter (FR-004)."""
    course_id: UUID
    course_title: str
    current_chapter: ChapterMetadata
    last_accessed: datetime
```

---

## Error Response Schemas

Reuse from 002-content-management:

```python
class ErrorDetail(BaseModel):
    """Standard error response."""
    error: str  # e.g., "not_found", "invalid_chapter"
    message: str
    details: dict | None = None


class HTTPError(BaseModel):
    """HTTP error wrapper."""
    status_code: int
    detail: ErrorDetail
```

### Navigation-Specific Errors

| Status | Error Code | When |
|--------|------------|------|
| 404 | `chapter_not_found` | Invalid chapter_id in navigation |
| 404 | `course_not_found` | Invalid course_id in TOC |
| 404 | `user_not_found` | Invalid user_id in current-chapter |
| 404 | `position_not_found` | User has no position for course |

---

## Helper Functions

### Lock Status Computation

```python
PREMIUM_TIERS = frozenset({"premium", "pro", "team"})


def compute_is_locked(is_premium: bool, user_tier: str | None) -> bool:
    """
    Determine if chapter is locked for given user tier.

    Args:
        is_premium: Chapter's premium flag
        user_tier: User's subscription tier (None if unauthenticated)

    Returns:
        True if chapter is locked (inaccessible) for this user
    """
    if not is_premium:
        return False  # Free content is never locked
    if user_tier is None:
        return True   # Unauthenticated cannot access premium
    return user_tier.lower() not in PREMIUM_TIERS
```

---

## Database Migrations

### Migration: Create user_positions Table

```python
# alembic/versions/005_create_user_positions.py

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


def upgrade():
    op.create_table(
        "user_positions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("course_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("current_chapter_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("last_accessed", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["current_chapter_id"], ["chapters.id"], ondelete="SET NULL"),
        sa.UniqueConstraint("user_id", "course_id", name="uq_user_course_position"),
    )
    op.create_index("ix_user_positions_user_id", "user_positions", ["user_id"])
    op.create_index("ix_user_positions_course_id", "user_positions", ["course_id"])


def downgrade():
    op.drop_table("user_positions")
```

---

## Indexes Summary

| Table | Index | Columns | Type | Rationale |
|-------|-------|---------|------|-----------|
| user_positions | ix_user_positions_user_id | user_id | BTREE | Fast user lookup |
| user_positions | ix_user_positions_course_id | course_id | BTREE | Fast course lookup |
| user_positions | uq_user_course_position | (user_id, course_id) | UNIQUE | One position per user per course |
| chapters | ix_chapters_course_order | (course_id, order) | BTREE | Navigation queries (from 002) |

---

## Validation Rules Summary

### UserPosition
- user_id: Required, valid UUID
- course_id: Required, must reference existing course
- current_chapter_id: Optional (NULL when chapter deleted), must reference chapter in same course when set
- last_accessed: Required, defaults to now

### Navigation Responses
- ChapterMetadata: All fields required, is_locked computed server-side
- TOCChapter: is_completed omitted when unauthenticated
- TableOfContentsResponse: completed_count omitted when unauthenticated
