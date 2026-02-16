# Quickstart: Chapter Navigation System

**Feature**: 003-chapter-navigation
**Date**: 2026-02-05

## Prerequisites

- 001-foundational-infrastructure implemented (database, base models)
- 002-content-management implemented (Course, Chapter models)
- Python 3.11+
- PostgreSQL database running

## Quick Setup

### 1. Verify Dependencies

```bash
# Check that 002-content-management tables exist
cd backend
python -c "from src.models import Course, Chapter; print('Models OK')"
```

### 2. Create UserPosition Model

Create `backend/src/models/user_position.py`:

```python
from sqlalchemy import DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from datetime import datetime
from uuid import UUID

from .base import Base


class UserPosition(Base):
    __tablename__ = "user_positions"

    user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False, index=True)
    course_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("courses.id", ondelete="CASCADE"), nullable=False
    )
    current_chapter_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("chapters.id", ondelete="SET NULL"), nullable=True
    )
    last_accessed: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )

    course: Mapped["Course"] = relationship()
    current_chapter: Mapped["Chapter | None"] = relationship()

    __table_args__ = (
        UniqueConstraint("user_id", "course_id", name="uq_user_course_position"),
    )
```

### 3. Run Migration

```bash
# Generate migration
alembic revision --autogenerate -m "add_user_positions"

# Apply migration
alembic upgrade head
```

### 4. Create Navigation Schemas

Create `backend/src/schemas/navigation.py`:

```python
from pydantic import BaseModel, ConfigDict
from uuid import UUID
from datetime import datetime
from typing import Any

PREMIUM_TIERS = frozenset({"premium", "pro", "team"})


def compute_is_locked(is_premium: bool, user_tier: str | None) -> bool:
    if not is_premium:
        return False
    if user_tier is None:
        return True
    return user_tier.lower() not in PREMIUM_TIERS


class ChapterMetadata(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    title: str
    order: int
    is_locked: bool


class NextChapterResponse(BaseModel):
    chapter: ChapterMetadata | None
    message: str | None = None


class PreviousChapterResponse(BaseModel):
    chapter: ChapterMetadata | None
    message: str | None = None


class TOCChapter(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    title: str
    order: int
    is_locked: bool
    is_completed: bool | None = None


class TableOfContentsResponse(BaseModel):
    course_id: UUID
    course_title: str
    chapters: list[TOCChapter]
    total_chapters: int
    completed_count: int | None = None


class CurrentChapterResponse(BaseModel):
    course_id: UUID
    course_title: str
    current_chapter: ChapterMetadata
    last_accessed: datetime
```

### 5. Create Navigation Service

Create `backend/src/services/navigation_service.py`:

```python
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import Chapter, Course, UserPosition
from src.schemas.navigation import (
    ChapterMetadata, compute_is_locked,
    NextChapterResponse, PreviousChapterResponse,
    TOCChapter, TableOfContentsResponse,
    CurrentChapterResponse
)


class NavigationService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_next_chapter(
        self, chapter_id: UUID, user_tier: str | None = None
    ) -> NextChapterResponse:
        # Get current chapter
        current = await self._get_chapter(chapter_id)
        if not current:
            raise ValueError(f"Chapter {chapter_id} not found")

        # Find next chapter by order
        result = await self.db.execute(
            select(Chapter)
            .where(Chapter.course_id == current.course_id)
            .where(Chapter.order > current.order)
            .order_by(Chapter.order.asc())
            .limit(1)
        )
        next_chapter = result.scalar_one_or_none()

        if next_chapter:
            return NextChapterResponse(
                chapter=ChapterMetadata(
                    id=next_chapter.id,
                    title=next_chapter.title,
                    order=next_chapter.order,
                    is_locked=compute_is_locked(next_chapter.is_premium, user_tier)
                )
            )
        return NextChapterResponse(chapter=None, message="No next chapter")

    async def get_previous_chapter(
        self, chapter_id: UUID, user_tier: str | None = None
    ) -> PreviousChapterResponse:
        current = await self._get_chapter(chapter_id)
        if not current:
            raise ValueError(f"Chapter {chapter_id} not found")

        result = await self.db.execute(
            select(Chapter)
            .where(Chapter.course_id == current.course_id)
            .where(Chapter.order < current.order)
            .order_by(Chapter.order.desc())
            .limit(1)
        )
        prev_chapter = result.scalar_one_or_none()

        if prev_chapter:
            return PreviousChapterResponse(
                chapter=ChapterMetadata(
                    id=prev_chapter.id,
                    title=prev_chapter.title,
                    order=prev_chapter.order,
                    is_locked=compute_is_locked(prev_chapter.is_premium, user_tier)
                )
            )
        return PreviousChapterResponse(chapter=None, message="No previous chapter")

    async def get_toc(
        self, course_id: UUID, user_tier: str | None = None, user_id: UUID | None = None
    ) -> TableOfContentsResponse:
        # Get course
        course = await self._get_course(course_id)
        if not course:
            raise ValueError(f"Course {course_id} not found")

        # Get all chapters ordered
        result = await self.db.execute(
            select(Chapter)
            .where(Chapter.course_id == course_id)
            .order_by(Chapter.order.asc())
        )
        chapters = result.scalars().all()

        # Build TOC chapters
        toc_chapters = [
            TOCChapter(
                id=ch.id,
                title=ch.title,
                order=ch.order,
                is_locked=compute_is_locked(ch.is_premium, user_tier),
                is_completed=None  # TODO: Get from progress tracking
            )
            for ch in chapters
        ]

        return TableOfContentsResponse(
            course_id=course.id,
            course_title=course.title,
            chapters=toc_chapters,
            total_chapters=len(chapters),
            completed_count=None  # TODO: Get from progress tracking
        )

    async def _get_chapter(self, chapter_id: UUID) -> Chapter | None:
        result = await self.db.execute(
            select(Chapter).where(Chapter.id == chapter_id)
        )
        return result.scalar_one_or_none()

    async def _get_course(self, course_id: UUID) -> Course | None:
        result = await self.db.execute(
            select(Course).where(Course.id == course_id)
        )
        return result.scalar_one_or_none()
```

### 6. Create Navigation API

Create `backend/src/api/navigation.py`:

```python
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db
from src.services.navigation_service import NavigationService
from src.schemas.navigation import (
    NextChapterResponse, PreviousChapterResponse,
    TableOfContentsResponse, CurrentChapterResponse
)

router = APIRouter(prefix="/api/v1", tags=["navigation"])


def get_user_tier(x_user_tier: str | None = Header(None)) -> str | None:
    """Extract user tier from header (placeholder for auth)."""
    return x_user_tier


@router.get("/chapters/{chapter_id}/next", response_model=NextChapterResponse)
async def get_next_chapter(
    chapter_id: UUID,
    db: AsyncSession = Depends(get_db),
    user_tier: str | None = Depends(get_user_tier)
):
    service = NavigationService(db)
    try:
        return await service.get_next_chapter(chapter_id, user_tier)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/chapters/{chapter_id}/previous", response_model=PreviousChapterResponse)
async def get_previous_chapter(
    chapter_id: UUID,
    db: AsyncSession = Depends(get_db),
    user_tier: str | None = Depends(get_user_tier)
):
    service = NavigationService(db)
    try:
        return await service.get_previous_chapter(chapter_id, user_tier)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/courses/{course_id}/toc", response_model=TableOfContentsResponse)
async def get_table_of_contents(
    course_id: UUID,
    db: AsyncSession = Depends(get_db),
    user_tier: str | None = Depends(get_user_tier)
):
    service = NavigationService(db)
    try:
        return await service.get_toc(course_id, user_tier)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
```

### 7. Register Router

In `backend/src/main.py`:

```python
from src.api.navigation import router as navigation_router

app.include_router(navigation_router)
```

### 8. Verify Installation

```bash
# Run tests
pytest tests/

# Start server
uvicorn src.main:app --reload

# Test endpoints
curl http://localhost:8000/api/v1/courses/{course_id}/toc
```

## Testing the Endpoints

### Next Chapter

```bash
curl -X GET "http://localhost:8000/api/v1/chapters/{chapter_id}/next" \
  -H "X-User-Tier: premium"
```

### Previous Chapter

```bash
curl -X GET "http://localhost:8000/api/v1/chapters/{chapter_id}/previous" \
  -H "X-User-Tier: free"
```

### Table of Contents

```bash
curl -X GET "http://localhost:8000/api/v1/courses/{course_id}/toc" \
  -H "X-User-Tier: premium"
```

## Common Issues

### Issue: Chapter not found
- Verify chapter UUID is valid
- Check database has chapters: `SELECT * FROM chapters;`

### Issue: Lock status incorrect
- Verify X-User-Tier header is being sent
- Check is_premium flag on chapters

### Issue: Migration fails
- Ensure courses and chapters tables exist (from 002-content-management)
- Check foreign key constraints
