"""
Progress tracking Pydantic schemas — request/response models for progress APIs.
"""
from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# --- Request Schemas ---


class ProgressUpdateRequest(BaseModel):
    """Request to update chapter progress status."""
    status: str = Field(
        ...,
        pattern="^(not_started|in_progress|completed)$",
        description="New status for the chapter",
    )


# --- Response Schemas ---


class AchievementResponse(BaseModel):
    """An achievement (earned or available)."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: str
    icon: str | None
    earned: bool
    earned_at: datetime | None


class ProgressUpdateResponse(BaseModel):
    """Response after updating chapter progress."""
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID
    chapter_id: UUID
    status: str
    started_at: datetime | None
    completed_at: datetime | None
    last_accessed: datetime
    newly_awarded_achievements: list[AchievementResponse] = []


class CourseProgressSummary(BaseModel):
    """Progress summary for a single course."""
    course_id: UUID
    course_title: str
    total_chapters: int
    completed_chapters: int
    in_progress_chapters: int
    completion_percentage: float = Field(
        ..., ge=0, le=100,
        description="Rounded to one decimal place",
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
        description="Rounded to one decimal place",
    )
    courses: list[CourseProgressSummary]


class ChapterProgressItem(BaseModel):
    """Progress status for a single chapter."""
    chapter_id: UUID
    title: str
    order: int
    status: str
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


class StreakResponse(BaseModel):
    """User's streak information."""
    user_id: UUID
    current_streak: int = Field(..., ge=0)
    longest_streak: int = Field(..., ge=0)
    last_activity_date: date | None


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


class AchievementsResponse(BaseModel):
    """All achievements for a user."""
    user_id: UUID
    earned_count: int
    total_available: int
    achievements: list[AchievementResponse]
