"""
Navigation response schemas for chapter navigation system.
All schemas are deterministic — zero LLM calls (SC-007).
"""
from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, model_serializer


# --- Lock computation helper ---

PREMIUM_TIERS = frozenset({"premium", "pro", "team"})


def compute_is_locked(is_premium: bool, user_tier: str | None) -> bool:
    """
    Determine if chapter is locked for given user tier.

    Args:
        is_premium: Chapter's premium flag.
        user_tier: User's subscription tier (None if unauthenticated).

    Returns:
        True if chapter is locked (inaccessible) for this user.
    """
    if not is_premium:
        return False  # Free content is never locked
    if user_tier is None:
        return True  # Unauthenticated cannot access premium
    return user_tier.lower() not in PREMIUM_TIERS


# --- Navigation error codes ---

class NavigationErrorCode:
    CHAPTER_NOT_FOUND = "chapter_not_found"
    COURSE_NOT_FOUND = "course_not_found"
    USER_NOT_FOUND = "user_not_found"
    POSITION_NOT_FOUND = "position_not_found"
    INVALID_UUID = "invalid_uuid"


# --- Base schema ---

class ChapterMetadata(BaseModel):
    """Lightweight chapter info for navigation (FR-006)."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    order: int
    is_locked: bool


# --- Next / Previous responses ---

class NextChapterResponse(BaseModel):
    """Response for GET /chapters/{chapter_id}/next."""
    chapter: ChapterMetadata | None = None
    message: str | None = None


class PreviousChapterResponse(BaseModel):
    """Response for GET /chapters/{chapter_id}/previous."""
    chapter: ChapterMetadata | None = None
    message: str | None = None


# --- Table of Contents ---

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
        data: dict[str, Any] = {
            "id": str(self.id),
            "title": self.title,
            "order": self.order,
            "is_locked": self.is_locked,
        }
        if self.is_completed is not None:
            data["is_completed"] = self.is_completed
        return data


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
        data: dict[str, Any] = {
            "course_id": str(self.course_id),
            "course_title": self.course_title,
            "chapters": [ch.model_dump() for ch in self.chapters],
            "total_chapters": self.total_chapters,
        }
        if self.completed_count is not None:
            data["completed_count"] = self.completed_count
        return data


# --- Current Chapter ---

class CurrentChapterResponse(BaseModel):
    """Response for GET /users/{user_id}/current-chapter (FR-004)."""
    course_id: UUID
    course_title: str
    current_chapter: ChapterMetadata
    last_accessed: datetime
