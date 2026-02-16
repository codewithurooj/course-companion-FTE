"""
Courses API endpoints.
GET /courses - List all courses
GET /courses/{course_id} - Get course details
"""
from uuid import UUID

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db
from src.services.course_service import get_course_service, CourseNotFoundError
from src.schemas.course import CoursesListResponse, CourseDetail, CourseListItem, PaginationMeta, ChapterPreview
from src.schemas.errors import ErrorCode, ErrorDetail, HTTPError

router = APIRouter(prefix="/courses", tags=["Courses"])


@router.get(
    "",
    response_model=CoursesListResponse,
    summary="List all courses",
    description="Returns a paginated list of all published courses with metadata.",
)
async def list_courses(
    offset: int = Query(default=0, ge=0, description="Number of items to skip"),
    limit: int = Query(default=20, ge=1, le=100, description="Maximum items to return"),
    session: AsyncSession = Depends(get_db),
):
    """List all published courses with pagination."""
    service = get_course_service()
    result = await service.list_courses(session, offset=offset, limit=limit)

    # Convert to response schema
    courses = [
        CourseListItem(
            id=c["id"],
            title=c["title"],
            description=c["description"],
            slug=c["slug"],
            thumbnail_url=c["thumbnail_url"],
            chapter_count=c["chapter_count"],
            total_duration_minutes=c["total_duration_minutes"],
            free_chapter_count=c["free_chapter_count"],
        )
        for c in result["courses"]
    ]

    pagination = PaginationMeta(
        offset=result["pagination"]["offset"],
        limit=result["pagination"]["limit"],
        total=result["pagination"]["total"],
        has_more=result["pagination"]["has_more"],
    )

    return CoursesListResponse(courses=courses, pagination=pagination)


@router.get(
    "/{course_id}",
    response_model=CourseDetail,
    responses={
        404: {"model": HTTPError, "description": "Course not found"},
    },
    summary="Get course details",
    description="Returns detailed information about a specific course including chapter previews.",
)
async def get_course(
    course_id: UUID,
    session: AsyncSession = Depends(get_db),
):
    """Get course by ID with chapter previews."""
    service = get_course_service()
    try:
        result = await service.get_course_by_id(session, course_id)
    except CourseNotFoundError:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(
                error=ErrorCode.NOT_FOUND,
                message="Course not found",
                details={"course_id": str(course_id)},
            ).model_dump(),
        )

    # Convert to response schema
    chapters = [
        ChapterPreview(
            id=ch["id"],
            title=ch["title"],
            order=ch["order"],
            estimated_minutes=ch["estimated_minutes"],
            is_premium=ch["is_premium"],
        )
        for ch in result["chapters"]
    ]

    return CourseDetail(
        id=result["id"],
        title=result["title"],
        description=result["description"],
        slug=result["slug"],
        thumbnail_url=result["thumbnail_url"],
        chapter_count=result["chapter_count"],
        total_duration_minutes=result["total_duration_minutes"],
        free_chapter_count=result["free_chapter_count"],
        is_published=result["is_published"],
        created_at=result["created_at"],
        updated_at=result["updated_at"],
        chapters=chapters,
    )
