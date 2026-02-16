"""
CourseService — handles course listing and retrieval.
Phase 1: Deterministic queries, no LLM processing.
"""
import logging
from uuid import UUID
from typing import Any

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.models.course import Course
from src.models.chapter import Chapter

logger = logging.getLogger(__name__)


class CourseNotFoundError(Exception):
    """Course not found."""

    def __init__(self, course_id: UUID):
        super().__init__(f"Course not found: {course_id}")
        self.course_id = course_id


class CourseService:
    """Service for course operations."""

    async def list_courses(
        self,
        session: AsyncSession,
        offset: int = 0,
        limit: int = 20,
    ) -> dict[str, Any]:
        """
        List published courses with pagination.

        Args:
            session: Database session.
            offset: Number of items to skip.
            limit: Maximum items to return.

        Returns:
            Dict with 'courses' list and 'pagination' metadata.
        """
        # Query published courses with eager-loaded chapters
        query = (
            select(Course)
            .where(Course.is_published == True)
            .options(selectinload(Course.chapters))
            .order_by(Course.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await session.execute(query)
        courses = result.scalars().all()

        # Count total published courses
        count_query = (
            select(func.count())
            .select_from(Course)
            .where(Course.is_published == True)
        )
        count_result = await session.execute(count_query)
        total = count_result.scalar() or 0

        # Build response
        course_list = []
        for course in courses:
            chapters = course.chapters or []
            chapter_count = len(chapters)
            total_duration = sum(ch.estimated_minutes for ch in chapters)
            free_count = sum(1 for ch in chapters if not ch.is_premium)

            course_list.append({
                "id": course.id,
                "title": course.title,
                "description": course.description,
                "slug": course.slug,
                "thumbnail_url": course.thumbnail_url,
                "chapter_count": chapter_count,
                "total_duration_minutes": total_duration,
                "free_chapter_count": free_count,
            })

        has_more = (offset + len(courses)) < total

        return {
            "courses": course_list,
            "pagination": {
                "offset": offset,
                "limit": limit,
                "total": total,
                "has_more": has_more,
            },
        }

    async def get_course_by_id(
        self,
        session: AsyncSession,
        course_id: UUID,
    ) -> dict[str, Any]:
        """
        Get course by ID with chapter previews.

        Args:
            session: Database session.
            course_id: Course UUID.

        Returns:
            Course details with chapter previews.

        Raises:
            CourseNotFoundError: If course doesn't exist.
        """
        query = (
            select(Course)
            .where(Course.id == course_id)
            .options(selectinload(Course.chapters))
        )
        result = await session.execute(query)
        course = result.scalar_one_or_none()

        if not course:
            raise CourseNotFoundError(course_id)

        chapters = course.chapters or []
        chapter_count = len(chapters)
        total_duration = sum(ch.estimated_minutes for ch in chapters)
        free_count = sum(1 for ch in chapters if not ch.is_premium)

        # Build chapter previews ordered by order field
        chapter_previews = [
            {
                "id": ch.id,
                "title": ch.title,
                "order": ch.order,
                "estimated_minutes": ch.estimated_minutes,
                "is_premium": ch.is_premium,
            }
            for ch in sorted(chapters, key=lambda c: c.order)
        ]

        return {
            "id": course.id,
            "title": course.title,
            "description": course.description,
            "slug": course.slug,
            "thumbnail_url": course.thumbnail_url,
            "chapter_count": chapter_count,
            "total_duration_minutes": total_duration,
            "free_chapter_count": free_count,
            "is_published": course.is_published,
            "created_at": course.created_at,
            "updated_at": course.updated_at,
            "chapters": chapter_previews,
        }


# Singleton instance
_course_service: CourseService | None = None


def get_course_service() -> CourseService:
    """Get or create singleton CourseService instance."""
    global _course_service
    if _course_service is None:
        _course_service = CourseService()
    return _course_service
