# Data Model: Foundational Infrastructure

**Feature**: 001-foundational-infrastructure
**Date**: 2026-02-05
**Status**: Complete

## Entity Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                        Course Companion FTE                          │
│                          Data Model (Phase 1)                        │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│   ┌──────────┐     ┌──────────┐     ┌──────────┐     ┌──────────┐  │
│   │   User   │     │  Course  │     │ Chapter  │     │   Quiz   │  │
│   └────┬─────┘     └────┬─────┘     └────┬─────┘     └────┬─────┘  │
│        │                │                │                │         │
│        │                │    1:N         │     1:1        │         │
│        │                └────────────────┼────────────────┘         │
│        │                                 │                          │
│        │           User Progress         │                          │
│        └─────────────────────────────────┘                          │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

## Base Model

All entities inherit from a common base with standard fields.

```python
from datetime import datetime
from uuid import UUID, uuid4
from sqlalchemy import Column, DateTime, func
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

class Base(DeclarativeBase):
    """Base model with common fields for all entities."""

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        default=uuid4
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )
```

---

## Entity: User

Represents a learner using the Course Companion platform.

### Schema

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUID | PK, auto-gen | Unique identifier |
| `email` | String(255) | Unique, Not Null | User email address |
| `display_name` | String(100) | Not Null | Display name for UI |
| `subscription_tier` | Enum | Not Null, Default: 'free' | Access level |
| `created_at` | DateTime | Auto-gen | Account creation time |
| `updated_at` | DateTime | Auto-update | Last modification time |

### Subscription Tiers

```python
from enum import Enum

class SubscriptionTier(str, Enum):
    FREE = "free"           # First 3 chapters, basic quizzes
    PREMIUM = "premium"     # All chapters, progress tracking
    PRO = "pro"             # Premium + Adaptive Path + LLM Assessments
    TEAM = "team"           # Pro + Analytics + Multiple seats
```

### SQLAlchemy Model

```python
from sqlalchemy import String, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column

class User(Base):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True
    )
    display_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )
    subscription_tier: Mapped[SubscriptionTier] = mapped_column(
        SQLEnum(SubscriptionTier),
        nullable=False,
        default=SubscriptionTier.FREE
    )
```

### Validation Rules

- Email: Valid email format, max 255 characters
- Display Name: 1-100 characters, no leading/trailing whitespace
- Tier: Must be valid enum value

---

## Entity: Course

Represents a complete learning course with multiple chapters.

### Schema

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUID | PK, auto-gen | Unique identifier |
| `title` | String(200) | Not Null | Course title |
| `description` | Text | Nullable | Course description |
| `slug` | String(100) | Unique, Not Null | URL-friendly identifier |
| `is_published` | Boolean | Default: False | Visibility flag |
| `created_at` | DateTime | Auto-gen | Creation time |
| `updated_at` | DateTime | Auto-update | Last modification |

### SQLAlchemy Model

```python
from sqlalchemy import String, Text, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship

class Course(Base):
    __tablename__ = "courses"

    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )
    slug: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
        index=True
    )
    is_published: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )

    # Relationships
    chapters: Mapped[list["Chapter"]] = relationship(
        back_populates="course",
        order_by="Chapter.order"
    )
```

### Validation Rules

- Title: 1-200 characters
- Slug: Lowercase alphanumeric with hyphens, 1-100 characters
- Description: Optional, no length limit

---

## Entity: Chapter

Represents a single unit of learning content within a course.

### Schema

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUID | PK, auto-gen | Unique identifier |
| `course_id` | UUID | FK (courses.id), Not Null | Parent course |
| `title` | String(200) | Not Null | Chapter title |
| `content_path` | String(500) | Nullable | R2 storage path |
| `order` | Integer | Not Null | Sequence within course |
| `estimated_minutes` | Integer | Default: 15 | Estimated read time |
| `is_free` | Boolean | Default: False | Free tier access |
| `created_at` | DateTime | Auto-gen | Creation time |
| `updated_at` | DateTime | Auto-update | Last modification |

### SQLAlchemy Model

```python
from sqlalchemy import String, Integer, Boolean, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PGUUID

class Chapter(Base):
    __tablename__ = "chapters"

    course_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("courses.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )
    content_path: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )
    order: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )
    estimated_minutes: Mapped[int] = mapped_column(
        Integer,
        default=15,
        nullable=False
    )
    is_free: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )

    # Relationships
    course: Mapped["Course"] = relationship(back_populates="chapters")
    quiz: Mapped["Quiz | None"] = relationship(
        back_populates="chapter",
        uselist=False
    )

    # Constraints
    __table_args__ = (
        UniqueConstraint("course_id", "order", name="uq_chapter_order"),
    )
```

### Validation Rules

- Title: 1-200 characters
- Content Path: Valid R2 path format (e.g., "courses/python-101/chapter-1.md")
- Order: Positive integer, unique within course
- Estimated Minutes: Positive integer, default 15

---

## Entity: Quiz

Represents an assessment tied to a chapter.

### Schema

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUID | PK, auto-gen | Unique identifier |
| `chapter_id` | UUID | FK (chapters.id), Unique | Parent chapter |
| `title` | String(200) | Not Null | Quiz title |
| `questions` | JSONB | Not Null | Array of question objects |
| `passing_score` | Integer | Default: 70 | Minimum % to pass |
| `quiz_type` | Enum | Default: 'practice' | Quiz category |
| `created_at` | DateTime | Auto-gen | Creation time |
| `updated_at` | DateTime | Auto-update | Last modification |

### Quiz Types

```python
from enum import Enum

class QuizType(str, Enum):
    PRACTICE = "practice"   # No impact on progress
    GRADED = "graded"       # Affects completion status
```

### Question Schema (JSONB)

```python
from pydantic import BaseModel

class QuizOption(BaseModel):
    id: str           # e.g., "a", "b", "c", "d"
    text: str         # Option text
    is_correct: bool  # Correct answer flag

class QuizQuestion(BaseModel):
    id: str                  # Unique within quiz
    text: str                # Question text
    options: list[QuizOption]  # 2-6 options
    explanation: str | None  # Shown after answer
```

### SQLAlchemy Model

```python
from sqlalchemy import String, Integer, ForeignKey, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

class Quiz(Base):
    __tablename__ = "quizzes"

    chapter_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("chapters.id", ondelete="CASCADE"),
        unique=True,
        nullable=False
    )
    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )
    questions: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False
    )
    passing_score: Mapped[int] = mapped_column(
        Integer,
        default=70,
        nullable=False
    )
    quiz_type: Mapped[QuizType] = mapped_column(
        SQLEnum(QuizType),
        default=QuizType.PRACTICE,
        nullable=False
    )

    # Relationships
    chapter: Mapped["Chapter"] = relationship(back_populates="quiz")
```

### Validation Rules

- Title: 1-200 characters
- Passing Score: 0-100 integer
- Questions: Must have at least 1 question, each with 2+ options
- Quiz Type: Valid enum value

---

## Indexes

| Table | Index | Columns | Type | Rationale |
|-------|-------|---------|------|-----------|
| users | ix_users_email | email | UNIQUE | Email lookups |
| courses | ix_courses_slug | slug | UNIQUE | Slug lookups |
| chapters | ix_chapters_course_id | course_id | BTREE | Course chapters query |
| chapters | uq_chapter_order | (course_id, order) | UNIQUE | Order uniqueness |

---

## Migration Strategy

### Initial Migration

Creates all tables with proper constraints and indexes.

```sql
-- 001_initial_schema.sql (Alembic will generate)

CREATE TYPE subscriptiontier AS ENUM ('free', 'premium', 'pro', 'team');
CREATE TYPE quiztype AS ENUM ('practice', 'graded');

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    display_name VARCHAR(100) NOT NULL,
    subscription_tier subscriptiontier NOT NULL DEFAULT 'free',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE courses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(200) NOT NULL,
    description TEXT,
    slug VARCHAR(100) UNIQUE NOT NULL,
    is_published BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE chapters (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    course_id UUID NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    title VARCHAR(200) NOT NULL,
    content_path VARCHAR(500),
    "order" INTEGER NOT NULL,
    estimated_minutes INTEGER NOT NULL DEFAULT 15,
    is_free BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(course_id, "order")
);

CREATE TABLE quizzes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    chapter_id UUID UNIQUE NOT NULL REFERENCES chapters(id) ON DELETE CASCADE,
    title VARCHAR(200) NOT NULL,
    questions JSONB NOT NULL,
    passing_score INTEGER NOT NULL DEFAULT 70,
    quiz_type quiztype NOT NULL DEFAULT 'practice',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX ix_users_email ON users(email);
CREATE INDEX ix_courses_slug ON courses(slug);
CREATE INDEX ix_chapters_course_id ON chapters(course_id);
```

---

## Entity Relationships Summary

| Relationship | Type | Cascade | Description |
|--------------|------|---------|-------------|
| Course → Chapter | 1:N | DELETE | Course contains chapters |
| Chapter → Quiz | 1:1 | DELETE | Chapter has optional quiz |
| Course → Chapter.order | Constraint | N/A | Unique order per course |

---

## Pydantic Schemas (API Layer)

These schemas are used for API request/response validation, separate from SQLAlchemy models.

```python
# schemas/user.py
from pydantic import BaseModel, EmailStr
from uuid import UUID
from datetime import datetime

class UserBase(BaseModel):
    email: EmailStr
    display_name: str

class UserCreate(UserBase):
    pass

class UserResponse(UserBase):
    id: UUID
    subscription_tier: str
    created_at: datetime

    class Config:
        from_attributes = True
```

Full Pydantic schemas will be generated in Phase 2 implementation tasks.
