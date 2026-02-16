"""
Chapter response schemas per OpenAPI contract.
"""
from uuid import UUID

from pydantic import BaseModel, Field


class ChapterListItem(BaseModel):
    """Chapter item with version info for chapter list."""

    id: UUID
    title: str = Field(max_length=200)
    order: int = Field(ge=1)
    estimated_minutes: int = Field(ge=1)
    is_premium: bool
    current_version: int = Field(ge=1)


class ChapterContent(BaseModel):
    """Full chapter content response."""

    id: UUID
    title: str = Field(max_length=200)
    content: str
    content_type: str = Field(
        description="MIME type: text/markdown, text/plain, or application/json"
    )
    order: int = Field(ge=1)
    estimated_minutes: int = Field(ge=1)
    is_premium: bool
    version: int = Field(ge=1)


class ChapterListResponse(BaseModel):
    """Response for GET /courses/{course_id}/chapters endpoint."""

    course_id: UUID
    course_title: str
    chapters: list[ChapterListItem]


class ContentVersionInfo(BaseModel):
    """Content version metadata."""

    version_number: int = Field(ge=1)
    content_path: str
    content_hash: str | None = None
    created_by: str | None = None
