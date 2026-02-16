"""
Chapters API endpoints.
GET /chapters/{chapter_id} - Get chapter content
GET /courses/{course_id}/chapters - List chapters in a course
"""
from uuid import UUID

from fastapi import APIRouter, Depends, Query, HTTPException, Header
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db
from src.services.chapter_service import (
    get_chapter_service,
    ChapterNotFoundError,
    VersionNotFoundError,
)
from src.services.content_service import (
    get_content_service,
    ContentNotFoundError,
    StorageUnavailableError,
)
from src.services.access_service import get_access_service, AccessDeniedError
from src.services.course_service import CourseNotFoundError
from src.schemas.chapter import (
    ChapterContent,
    ChapterListItem,
    ChapterListResponse,
)
from src.schemas.errors import ErrorCode, ErrorDetail, HTTPError
from src.models.user import SubscriptionTier

router = APIRouter(tags=["Chapters"])


def _detect_content_type(content_path: str) -> str:
    """Detect content type from file path."""
    if content_path.endswith(".md"):
        return "text/markdown"
    elif content_path.endswith(".json"):
        return "application/json"
    else:
        return "text/plain"


@router.get(
    "/chapters/{chapter_id}",
    response_model=ChapterContent,
    responses={
        403: {"model": HTTPError, "description": "Premium subscription required"},
        404: {"model": HTTPError, "description": "Chapter not found"},
        503: {"model": HTTPError, "description": "Content storage unavailable"},
    },
    summary="Get chapter content",
    description="Returns the full chapter content exactly as stored in R2.",
)
async def get_chapter_content(
    chapter_id: UUID,
    version: int | None = Query(
        default=None,
        ge=1,
        description="Specific content version to retrieve. Returns latest if omitted.",
    ),
    x_user_tier: str | None = Header(
        default=None,
        alias="X-User-Tier",
        description="User's subscription tier for access control",
    ),
    session: AsyncSession = Depends(get_db),
):
    """Get chapter content with premium gating and optional versioning."""
    chapter_service = get_chapter_service()
    content_service = get_content_service()
    access_service = get_access_service()

    # Get chapter metadata
    try:
        chapter = await chapter_service.get_chapter_by_id(session, chapter_id)
    except ChapterNotFoundError:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(
                error=ErrorCode.NOT_FOUND,
                message="Chapter not found",
                details={"chapter_id": str(chapter_id)},
            ).model_dump(),
        )

    # Check premium access
    try:
        access_service.check_chapter_access(chapter, x_user_tier)
    except AccessDeniedError as e:
        raise HTTPException(
            status_code=403,
            detail=ErrorDetail(
                error=ErrorCode.PREMIUM_REQUIRED,
                message=str(e),
                details={
                    "chapter_id": str(chapter_id),
                    "required_tier": e.required_tier,
                },
            ).model_dump(),
        )

    # Determine content path (versioned or current)
    content_path = chapter.content_path
    content_version = chapter.current_version

    if version is not None:
        try:
            version_record = await chapter_service.get_content_version(
                session, chapter_id, version
            )
            content_path = version_record.content_path
            content_version = version_record.version_number
        except VersionNotFoundError:
            raise HTTPException(
                status_code=404,
                detail=ErrorDetail(
                    error=ErrorCode.VERSION_NOT_FOUND,
                    message=f"Version {version} not found",
                    details={"chapter_id": str(chapter_id), "version": version},
                ).model_dump(),
            )

    # Retrieve content from R2
    if content_path:
        try:
            content_bytes = content_service.get_content(content_path)
            content = content_bytes.decode("utf-8")
            content_type = _detect_content_type(content_path)
        except ContentNotFoundError:
            raise HTTPException(
                status_code=404,
                detail=ErrorDetail(
                    error=ErrorCode.NOT_FOUND,
                    message="Chapter content not found in storage",
                    details={"chapter_id": str(chapter_id)},
                ).model_dump(),
            )
        except StorageUnavailableError:
            return JSONResponse(
                status_code=503,
                headers={"Retry-After": "30"},
                content=ErrorDetail(
                    error=ErrorCode.SERVICE_UNAVAILABLE,
                    message="Content storage temporarily unavailable",
                    details={"retry_after": 30},
                ).model_dump(),
            )
    else:
        content = ""
        content_type = "text/plain"

    return ChapterContent(
        id=chapter.id,
        title=chapter.title,
        content=content,
        content_type=content_type,
        order=chapter.order,
        estimated_minutes=chapter.estimated_minutes,
        is_premium=chapter.is_premium,
        version=content_version,
    )


@router.get(
    "/courses/{course_id}/chapters",
    response_model=ChapterListResponse,
    responses={
        404: {"model": HTTPError, "description": "Course not found"},
    },
    summary="List course chapters",
    description="Returns an ordered list of all chapters in a course.",
)
async def list_course_chapters(
    course_id: UUID,
    session: AsyncSession = Depends(get_db),
):
    """List all chapters for a course."""
    chapter_service = get_chapter_service()

    try:
        result = await chapter_service.list_chapters_by_course(session, course_id)
    except CourseNotFoundError:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(
                error=ErrorCode.NOT_FOUND,
                message="Course not found",
                details={"course_id": str(course_id)},
            ).model_dump(),
        )

    chapters = [
        ChapterListItem(
            id=ch["id"],
            title=ch["title"],
            order=ch["order"],
            estimated_minutes=ch["estimated_minutes"],
            is_premium=ch["is_premium"],
            current_version=ch["current_version"],
        )
        for ch in result["chapters"]
    ]

    return ChapterListResponse(
        course_id=result["course_id"],
        course_title=result["course_title"],
        chapters=chapters,
    )
