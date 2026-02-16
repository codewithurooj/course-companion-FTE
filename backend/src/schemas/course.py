"""
Course response schemas per OpenAPI contract.
"""
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class ChapterPreview(BaseModel):
    """Chapter preview info for course details."""

    id: UUID
    title: str = Field(max_length=200)
    order: int = Field(ge=1)
    estimated_minutes: int = Field(ge=1)
    is_premium: bool


class CourseListItem(BaseModel):
    """Course item in list response."""

    id: UUID
    title: str = Field(max_length=200)
    description: str | None = None
    slug: str = Field(max_length=100)
    thumbnail_url: str | None = None
    chapter_count: int = Field(ge=0)
    total_duration_minutes: int = Field(ge=0)
    free_chapter_count: int = Field(ge=0)


class CourseDetail(CourseListItem):
    """Full course details including chapter previews."""

    is_published: bool
    created_at: datetime
    updated_at: datetime
    chapters: list[ChapterPreview]


class PaginationMeta(BaseModel):
    """Pagination metadata."""

    offset: int = Field(ge=0)
    limit: int = Field(ge=1)
    total: int = Field(ge=0)
    has_more: bool


class CoursesListResponse(BaseModel):
    """Response for GET /courses endpoint."""

    courses: list[CourseListItem]
    pagination: PaginationMeta
