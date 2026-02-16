"""
Navigation API endpoints.
GET /chapters/{chapter_id}/next      - Get next chapter metadata
GET /chapters/{chapter_id}/previous  - Get previous chapter metadata
GET /courses/{course_id}/toc         - Get table of contents
GET /users/{user_id}/current-chapter - Get user's current position
"""
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db
from src.schemas.navigation import (
    ChapterMetadata,
    CurrentChapterResponse,
    NavigationErrorCode,
    NextChapterResponse,
    PreviousChapterResponse,
    TOCChapter,
    TableOfContentsResponse,
)
from src.services.navigation_service import (
    ChapterNotFoundError,
    CourseNotFoundError,
    UserNotFoundError,
    get_navigation_service,
)

router = APIRouter(tags=["Navigation"])


def _get_user_tier(
    x_user_tier: str | None = Header(
        default=None,
        alias="X-User-Tier",
        description="User's subscription tier for lock status computation",
    ),
) -> str | None:
    """Extract user tier from request header."""
    return x_user_tier


# --- US1: Next Chapter ---


@router.get(
    "/chapters/{chapter_id}/next",
    response_model=NextChapterResponse,
    responses={
        404: {"description": "Chapter not found"},
    },
    summary="Get next chapter",
    description="Returns metadata for the next chapter in sequence.",
)
async def get_next_chapter(
    chapter_id: UUID,
    user_tier: str | None = Depends(_get_user_tier),
    session: AsyncSession = Depends(get_db),
):
    """Get the next chapter after the given chapter_id."""
    nav_service = get_navigation_service()

    try:
        next_chapter = await nav_service.get_next_chapter(
            session, chapter_id, user_tier
        )
    except ChapterNotFoundError:
        raise HTTPException(
            status_code=404,
            detail={
                "error": NavigationErrorCode.CHAPTER_NOT_FOUND,
                "message": f"Chapter {chapter_id} not found",
            },
        )

    if next_chapter is None:
        return NextChapterResponse(chapter=None, message="No next chapter")

    return NextChapterResponse(chapter=next_chapter)


# --- US2: Previous Chapter ---


@router.get(
    "/chapters/{chapter_id}/previous",
    response_model=PreviousChapterResponse,
    responses={
        404: {"description": "Chapter not found"},
    },
    summary="Get previous chapter",
    description="Returns metadata for the previous chapter in sequence.",
)
async def get_previous_chapter(
    chapter_id: UUID,
    user_tier: str | None = Depends(_get_user_tier),
    session: AsyncSession = Depends(get_db),
):
    """Get the previous chapter before the given chapter_id."""
    nav_service = get_navigation_service()

    try:
        prev_chapter = await nav_service.get_previous_chapter(
            session, chapter_id, user_tier
        )
    except ChapterNotFoundError:
        raise HTTPException(
            status_code=404,
            detail={
                "error": NavigationErrorCode.CHAPTER_NOT_FOUND,
                "message": f"Chapter {chapter_id} not found",
            },
        )

    if prev_chapter is None:
        return PreviousChapterResponse(
            chapter=None, message="No previous chapter"
        )

    return PreviousChapterResponse(chapter=prev_chapter)


# --- US3: Table of Contents ---


@router.get(
    "/courses/{course_id}/toc",
    response_model=TableOfContentsResponse,
    responses={
        404: {"description": "Course not found"},
    },
    summary="Get table of contents",
    description="Returns complete table of contents for a course.",
)
async def get_table_of_contents(
    course_id: UUID,
    user_tier: str | None = Depends(_get_user_tier),
    x_user_id: str | None = Header(
        default=None,
        alias="X-User-Id",
        description="User UUID for completion status",
    ),
    session: AsyncSession = Depends(get_db),
):
    """Get table of contents for a course."""
    nav_service = get_navigation_service()

    # Parse user_id from header
    user_id: UUID | None = None
    if x_user_id is not None:
        try:
            user_id = UUID(x_user_id)
        except ValueError:
            pass  # Treat invalid UUID as unauthenticated

    try:
        toc_data = await nav_service.get_toc(
            session, course_id, user_tier, user_id
        )
    except CourseNotFoundError:
        raise HTTPException(
            status_code=404,
            detail={
                "error": NavigationErrorCode.COURSE_NOT_FOUND,
                "message": f"Course {course_id} not found",
            },
        )

    chapters = [
        TOCChapter(
            id=ch["id"],
            title=ch["title"],
            order=ch["order"],
            is_locked=ch["is_locked"],
            is_completed=ch["is_completed"],
        )
        for ch in toc_data["chapters"]
    ]

    return TableOfContentsResponse(
        course_id=toc_data["course_id"],
        course_title=toc_data["course_title"],
        chapters=chapters,
        total_chapters=toc_data["total_chapters"],
        completed_count=toc_data["completed_count"],
    )


# --- US4: Current Chapter ---


@router.get(
    "/users/{user_id}/current-chapter",
    response_model=CurrentChapterResponse,
    responses={
        404: {"description": "User or position not found"},
    },
    summary="Get user's current chapter",
    description="Returns the user's current learning position.",
)
async def get_current_chapter(
    user_id: UUID,
    course_id: UUID | None = Query(
        default=None,
        description="Specific course UUID (uses last accessed if omitted)",
    ),
    user_tier: str | None = Depends(_get_user_tier),
    session: AsyncSession = Depends(get_db),
):
    """Get user's current chapter position."""
    nav_service = get_navigation_service()

    try:
        position_data = await nav_service.get_current_chapter(
            session, user_id, user_tier, course_id
        )
    except UserNotFoundError:
        raise HTTPException(
            status_code=404,
            detail={
                "error": NavigationErrorCode.USER_NOT_FOUND,
                "message": f"No learning position found for user {user_id}",
            },
        )
    except CourseNotFoundError:
        raise HTTPException(
            status_code=404,
            detail={
                "error": NavigationErrorCode.COURSE_NOT_FOUND,
                "message": "Course not found",
            },
        )

    return CurrentChapterResponse(
        course_id=position_data["course_id"],
        course_title=position_data["course_title"],
        current_chapter=position_data["current_chapter"],
        last_accessed=position_data["last_accessed"],
    )
