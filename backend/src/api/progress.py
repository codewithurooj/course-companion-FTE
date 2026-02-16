"""
Progress tracking API endpoints.
GET  /users/{user_id}/progress                    - Overall progress summary
GET  /users/{user_id}/progress/{course_id}        - Course-specific progress
PUT  /users/{user_id}/progress/{chapter_id}       - Update chapter status
GET  /users/{user_id}/streak                      - Learning streak
GET  /users/{user_id}/quiz-history                - Quiz attempt history
GET  /users/{user_id}/achievements                - Achievements
"""
from __future__ import annotations

from datetime import date, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db
from src.schemas.progress import (
    AchievementsResponse,
    CourseProgressResponse,
    OverallProgressResponse,
    ProgressUpdateRequest,
    ProgressUpdateResponse,
    QuizHistoryResponse,
    StreakResponse,
)
from src.services import achievement_service, progress_service, streak_service

router = APIRouter(tags=["Progress"])


# --- US3: Update Chapter Progress ---


@router.put(
    "/users/{user_id}/progress/{chapter_id}",
    response_model=ProgressUpdateResponse,
    responses={
        404: {"description": "Chapter not found"},
        422: {"description": "Invalid status value"},
    },
)
async def update_chapter_progress(
    user_id: UUID,
    chapter_id: UUID,
    body: ProgressUpdateRequest,
    db: AsyncSession = Depends(get_db),
):
    """Update progress status for a chapter. Triggers streak and achievement checks."""
    try:
        progress = await progress_service.upsert_progress(
            db, user_id, chapter_id, body.status
        )
    except ValueError as exc:
        error_key = str(exc)
        return JSONResponse(
            status_code=404,
            content={
                "error": error_key,
                "message": f"Resource '{error_key}' not found",
            },
        )

    # Update streak and check achievements on completion
    newly_awarded = []
    if body.status == "completed":
        streak = await streak_service.get_or_create_streak(db, user_id)
        streak_service.update_streak(streak, date.today())
        newly_awarded = await achievement_service.check_and_award_achievements(
            db, user_id, trigger_type="chapter_completed"
        )

    # Extract status value (handle enum)
    status_val = progress.status
    if hasattr(status_val, "value"):
        status_val = status_val.value

    return ProgressUpdateResponse(
        user_id=progress.user_id,
        chapter_id=progress.chapter_id,
        status=status_val,
        started_at=progress.started_at,
        completed_at=progress.completed_at,
        last_accessed=progress.last_accessed,
        newly_awarded_achievements=newly_awarded,
    )


# --- US1: Overall Progress ---


@router.get(
    "/users/{user_id}/progress",
    response_model=OverallProgressResponse,
    responses={
        404: {"description": "User not found"},
    },
)
async def get_overall_progress(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get user's overall progress summary across all courses."""
    try:
        return await progress_service.get_overall_progress(db, user_id)
    except ValueError as exc:
        error_key = str(exc)
        return JSONResponse(
            status_code=404,
            content={
                "error": error_key,
                "message": f"Resource '{error_key}' not found",
            },
        )


# --- US2: Course Progress ---


@router.get(
    "/users/{user_id}/progress/{course_id}",
    response_model=CourseProgressResponse,
    responses={
        404: {"description": "User or course not found"},
    },
)
async def get_course_progress(
    user_id: UUID,
    course_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get chapter-by-chapter progress for a specific course."""
    try:
        return await progress_service.get_course_progress(db, user_id, course_id)
    except ValueError as exc:
        error_key = str(exc)
        return JSONResponse(
            status_code=404,
            content={
                "error": error_key,
                "message": f"Resource '{error_key}' not found",
            },
        )


# --- US4: Streak ---


@router.get(
    "/users/{user_id}/streak",
    response_model=StreakResponse,
    responses={
        404: {"description": "User not found"},
    },
)
async def get_streak(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get user's learning streak."""
    streak = await streak_service.get_or_create_streak(db, user_id)
    return StreakResponse(
        user_id=user_id,
        current_streak=streak.current_streak,
        longest_streak=streak.longest_streak,
        last_activity_date=streak.last_activity_date,
    )


# --- US5: Quiz History ---


@router.get(
    "/users/{user_id}/quiz-history",
    response_model=QuizHistoryResponse,
    responses={
        404: {"description": "User not found"},
    },
)
async def get_quiz_history(
    user_id: UUID,
    course_id: UUID | None = Query(None, description="Filter by course"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """Get user's quiz attempt history."""
    try:
        return await progress_service.get_quiz_history(
            db, user_id, course_id=course_id, limit=limit, offset=offset
        )
    except ValueError as exc:
        error_key = str(exc)
        return JSONResponse(
            status_code=404,
            content={
                "error": error_key,
                "message": f"Resource '{error_key}' not found",
            },
        )


# --- US6: Achievements ---


@router.get(
    "/users/{user_id}/achievements",
    response_model=AchievementsResponse,
    responses={
        404: {"description": "User not found"},
    },
)
async def get_achievements(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get all achievements (earned and available) for a user."""
    try:
        return await achievement_service.get_user_achievements(db, user_id)
    except ValueError as exc:
        error_key = str(exc)
        return JSONResponse(
            status_code=404,
            content={
                "error": error_key,
                "message": f"Resource '{error_key}' not found",
            },
        )
