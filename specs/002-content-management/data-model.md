# Data Model: Content Management System

**Feature**: 002-content-management
**Date**: 2026-02-05
**Status**: Complete

## Entity Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    Content Management Data Model                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│   ┌──────────────┐     ┌──────────────┐     ┌──────────────────┐            │
│   │    Course    │────▶│   Chapter    │────▶│  ContentVersion  │            │
│   │   (1:N)      │     │   (1:N)      │     │     (history)    │            │
│   └──────────────┘     └──────────────┘     └──────────────────┘            │
│         │                    │                       │                       │
│         │                    │                       │                       │
│         ▼                    ▼                       ▼                       │
│   ┌──────────────────────────────────────────────────────────────┐          │
│   │                    Cloudflare R2 Bucket                       │          │
│   │  courses/{slug}/chapters/{order}_v{version}.md               │          │
│   └──────────────────────────────────────────────────────────────┘          │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Entity: Course (Enhanced from 001)

Represents a complete learning course. Extended with computed fields for content management.

### Schema

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUID | PK, auto-gen | Unique identifier |
| `title` | String(200) | Not Null | Course title |
| `description` | Text | Nullable | Course description |
| `slug` | String(100) | Unique, Not Null | URL-friendly identifier |
| `thumbnail_url` | String(500) | Nullable | Cover image URL |
| `is_published` | Boolean | Default: False | Visibility flag |
| `created_at` | DateTime | Auto-gen | Creation time |
| `updated_at` | DateTime | Auto-update | Last modification |

### SQLAlchemy Model

```python
from sqlalchemy import String, Text, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.ext.hybrid import hybrid_property

class Course(Base):
    __tablename__ = "courses"

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    slug: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False, index=True
    )
    thumbnail_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Relationships
    chapters: Mapped[list["Chapter"]] = relationship(
        back_populates="course",
        order_by="Chapter.order",
        cascade="all, delete-orphan"
    )

    @hybrid_property
    def chapter_count(self) -> int:
        """Computed: total number of chapters."""
        return len(self.chapters)

    @hybrid_property
    def total_duration_minutes(self) -> int:
        """Computed: sum of all chapter durations."""
        return sum(ch.estimated_minutes for ch in self.chapters)

    @hybrid_property
    def free_chapter_count(self) -> int:
        """Computed: number of free chapters."""
        return sum(1 for ch in self.chapters if ch.is_free)
```

### Pydantic Schemas

```python
from pydantic import BaseModel, ConfigDict
from uuid import UUID
from datetime import datetime

class CourseBase(BaseModel):
    title: str
    description: str | None = None
    slug: str
    thumbnail_url: str | None = None
    is_published: bool = False

class CourseListItem(BaseModel):
    """Minimal course info for list view."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    description: str | None
    slug: str
    thumbnail_url: str | None
    chapter_count: int
    total_duration_minutes: int
    free_chapter_count: int

class CourseDetail(CourseListItem):
    """Full course info with chapter previews."""
    is_published: bool
    created_at: datetime
    updated_at: datetime
    chapters: list["ChapterPreview"]

class CoursesListResponse(BaseModel):
    """Paginated course list response."""
    courses: list[CourseListItem]
    pagination: "PaginationMeta"
```

---

## Entity: Chapter (Enhanced from 001)

Represents a single unit of learning content with versioning support.

### Schema

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUID | PK, auto-gen | Unique identifier |
| `course_id` | UUID | FK (courses.id), Not Null | Parent course |
| `title` | String(200) | Not Null | Chapter title |
| `content_path` | String(500) | Not Null | R2 path to current version |
| `order` | Integer | Not Null | Sequence within course |
| `estimated_minutes` | Integer | Default: 15 | Estimated read time |
| `is_premium` | Boolean | Default: True | Premium content flag |
| `current_version` | Integer | Default: 1 | Current content version |
| `created_at` | DateTime | Auto-gen | Creation time |
| `updated_at` | DateTime | Auto-update | Last modification |

### SQLAlchemy Model

```python
from sqlalchemy import String, Integer, Boolean, ForeignKey, UniqueConstraint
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
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content_path: Mapped[str] = mapped_column(String(500), nullable=False)
    order: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=15, nullable=False)
    is_premium: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    current_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    # Relationships
    course: Mapped["Course"] = relationship(back_populates="chapters")
    versions: Mapped[list["ContentVersion"]] = relationship(
        back_populates="chapter",
        order_by="ContentVersion.version_number.desc()",
        cascade="all, delete-orphan"
    )

    # Constraints
    __table_args__ = (
        UniqueConstraint("course_id", "order", name="uq_chapter_course_order"),
    )

    @property
    def is_free(self) -> bool:
        """Inverse of is_premium for readability."""
        return not self.is_premium
```

### Pydantic Schemas

```python
from pydantic import BaseModel, ConfigDict, field_validator
from uuid import UUID
from datetime import datetime

class ChapterPreview(BaseModel):
    """Minimal chapter info for course detail view."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    order: int
    estimated_minutes: int
    is_premium: bool

class ChapterListItem(ChapterPreview):
    """Chapter info for chapter list endpoint."""
    current_version: int

class ChapterContent(BaseModel):
    """Full chapter with content."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    content: str  # Raw markdown/text content
    content_type: str  # e.g., "text/markdown"
    order: int
    estimated_minutes: int
    is_premium: bool
    version: int

class ChapterListResponse(BaseModel):
    """List of chapters for a course."""
    course_id: UUID
    course_title: str
    chapters: list[ChapterListItem]
```

---

## Entity: ContentVersion (New)

Tracks historical versions of chapter content for versioning support (FR-009, FR-010).

### Schema

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUID | PK, auto-gen | Unique identifier |
| `chapter_id` | UUID | FK (chapters.id), Not Null | Parent chapter |
| `version_number` | Integer | Not Null | Version number (1, 2, 3...) |
| `content_path` | String(500) | Not Null | R2 path for this version |
| `content_hash` | String(64) | Not Null | SHA-256 hash for integrity |
| `created_at` | DateTime | Auto-gen | When version was created |
| `created_by` | String(100) | Nullable | Who created this version |

### SQLAlchemy Model

```python
from sqlalchemy import String, Integer, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PGUUID

class ContentVersion(Base):
    __tablename__ = "content_versions"

    chapter_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("chapters.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    content_path: Mapped[str] = mapped_column(String(500), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    created_by: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Relationships
    chapter: Mapped["Chapter"] = relationship(back_populates="versions")

    # Constraints
    __table_args__ = (
        UniqueConstraint("chapter_id", "version_number", name="uq_content_version"),
    )
```

### Pydantic Schemas

```python
class ContentVersionInfo(BaseModel):
    """Version metadata."""
    model_config = ConfigDict(from_attributes=True)

    version_number: int
    created_at: datetime
    created_by: str | None
```

---

## Common Schemas

### Pagination

```python
class PaginationMeta(BaseModel):
    """Pagination metadata for list responses."""
    offset: int
    limit: int
    total: int
    has_more: bool = False

    @field_validator("has_more", mode="before")
    @classmethod
    def compute_has_more(cls, v, info):
        offset = info.data.get("offset", 0)
        limit = info.data.get("limit", 20)
        total = info.data.get("total", 0)
        return (offset + limit) < total
```

### Error Responses

```python
class ErrorDetail(BaseModel):
    """Standard error response."""
    error: str  # Error code (e.g., "not_found", "premium_required")
    message: str  # Human-readable message
    details: dict | None = None  # Additional context

class HTTPError(BaseModel):
    """HTTP error wrapper."""
    status_code: int
    detail: ErrorDetail
```

---

## R2 Content Path Convention

### Path Structure

```
courses/{course_slug}/chapters/{order:02d}_v{version}.md
```

### Examples

```
courses/python-fundamentals/chapters/01_v1.md
courses/python-fundamentals/chapters/01_v2.md  # Updated version
courses/python-fundamentals/chapters/02_v1.md
courses/advanced-fastapi/chapters/01_v1.md
```

### Content Types Supported (FR-008)

| Extension | Content-Type | Description |
|-----------|--------------|-------------|
| `.md` | text/markdown | Markdown with code blocks |
| `.json` | application/json | Structured content |
| `.txt` | text/plain | Plain text |

### Content Structure (Markdown Example)

```markdown
# Chapter Title

Introduction paragraph...

## Section 1: Concepts

Explanation text...

### Code Example

```python
def hello_world():
    print("Hello, World!")
```

## Section 2: Practice

More content...

> **Note**: Important callout

![Diagram](https://r2.example.com/images/diagram.png)
```

---

## Database Migrations

### Migration: Add thumbnail_url to courses

```python
# alembic/versions/002_add_thumbnail_url.py

def upgrade():
    op.add_column(
        "courses",
        sa.Column("thumbnail_url", sa.String(500), nullable=True)
    )

def downgrade():
    op.drop_column("courses", "thumbnail_url")
```

### Migration: Create content_versions table

```python
# alembic/versions/003_create_content_versions.py

def upgrade():
    op.create_table(
        "content_versions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("chapter_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("content_path", sa.String(500), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("created_by", sa.String(100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["chapter_id"], ["chapters.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("chapter_id", "version_number", name="uq_content_version"),
    )
    op.create_index("ix_content_versions_chapter_id", "content_versions", ["chapter_id"])

def downgrade():
    op.drop_table("content_versions")
```

### Migration: Add current_version to chapters

```python
# alembic/versions/004_add_chapter_version.py

def upgrade():
    op.add_column(
        "chapters",
        sa.Column("current_version", sa.Integer(), nullable=False, server_default="1")
    )

def downgrade():
    op.drop_column("chapters", "current_version")
```

---

## Indexes Summary

| Table | Index | Columns | Type | Rationale |
|-------|-------|---------|------|-----------|
| courses | ix_courses_slug | slug | UNIQUE | Slug lookups |
| courses | ix_courses_is_published | is_published (partial) | BTREE | Filter published |
| chapters | ix_chapters_course_id | course_id | BTREE | Course chapters query |
| chapters | uq_chapter_course_order | (course_id, order) | UNIQUE | Order uniqueness |
| content_versions | ix_content_versions_chapter_id | chapter_id | BTREE | Version history query |
| content_versions | uq_content_version | (chapter_id, version_number) | UNIQUE | Version uniqueness |

---

## Entity Relationships Summary

| Relationship | Type | Cascade | Description |
|--------------|------|---------|-------------|
| Course → Chapter | 1:N | DELETE | Course contains ordered chapters |
| Chapter → ContentVersion | 1:N | DELETE | Chapter has version history |

---

## Validation Rules Summary

### Course
- Title: 1-200 characters, required
- Slug: Lowercase alphanumeric with hyphens, 1-100 chars, unique
- Description: Optional, no limit
- Thumbnail URL: Optional, valid URL format if provided

### Chapter
- Title: 1-200 characters, required
- Order: Positive integer, unique within course
- Content Path: Valid R2 path format
- Estimated Minutes: Positive integer, default 15
- Is Premium: Boolean, default True (most content is premium)

### ContentVersion
- Version Number: Positive integer, unique per chapter
- Content Path: Valid R2 path format
- Content Hash: 64-character SHA-256 hex string
