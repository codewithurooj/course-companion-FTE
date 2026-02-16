"""
ChapterService — handles chapter retrieval and listing.
Phase 1: Deterministic queries, no LLM processing.
"""
import logging
from uuid import UUID
from typing import Any, TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.models.chapter import Chapter
from src.models.course import Course
from src.models.content_version import ContentVersion

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


class ChapterNotFoundError(Exception):
    """Chapter not found."""

    def __init__(self, chapter_id: UUID):
        super().__init__(f"Chapter not found: {chapter_id}")
        self.chapter_id = chapter_id


class VersionNotFoundError(Exception):
    """Content version not found."""

    def __init__(self, chapter_id: UUID, version: int):
        super().__init__(f"Version {version} not found for chapter {chapter_id}")
        self.chapter_id = chapter_id
        self.version = version


class ChapterService:
    """Service for chapter operations."""

    async def get_chapter_by_id(
        self,
        session: AsyncSession,
        chapter_id: UUID,
    ) -> Chapter:
        """
        Get chapter by ID.

        Args:
            session: Database session.
            chapter_id: Chapter UUID.

        Returns:
            Chapter model instance.

        Raises:
            ChapterNotFoundError: If chapter doesn't exist.
        """
        query = select(Chapter).where(Chapter.id == chapter_id)
        result = await session.execute(query)
        chapter = result.scalar_one_or_none()

        if not chapter:
            raise ChapterNotFoundError(chapter_id)

        return chapter

    async def list_chapters_by_course(
        self,
        session: AsyncSession,
        course_id: UUID,
    ) -> dict[str, Any]:
        """
        List all chapters for a course ordered by order field.

        Args:
            session: Database session.
            course_id: Course UUID.

        Returns:
            Dict with course_id, course_title, and chapters list.

        Raises:
            CourseNotFoundError: If course doesn't exist.
        """
        from src.services.course_service import CourseNotFoundError

        # First verify course exists
        course_query = select(Course).where(Course.id == course_id)
        course_result = await session.execute(course_query)
        course = course_result.scalar_one_or_none()

        if not course:
            raise CourseNotFoundError(course_id)

        # Get chapters ordered by order field
        chapters_query = (
            select(Chapter)
            .where(Chapter.course_id == course_id)
            .order_by(Chapter.order)
        )
        chapters_result = await session.execute(chapters_query)
        chapters = chapters_result.scalars().all()

        return {
            "course_id": course.id,
            "course_title": course.title,
            "chapters": [
                {
                    "id": ch.id,
                    "title": ch.title,
                    "order": ch.order,
                    "estimated_minutes": ch.estimated_minutes,
                    "is_premium": ch.is_premium,
                    "current_version": ch.current_version,
                }
                for ch in chapters
            ],
        }

    async def get_content_version(
        self,
        session: AsyncSession,
        chapter_id: UUID,
        version_number: int,
    ) -> ContentVersion:
        """
        Get a specific content version for a chapter.

        Args:
            session: Database session.
            chapter_id: Chapter UUID.
            version_number: Version number to retrieve.

        Returns:
            ContentVersion model instance.

        Raises:
            VersionNotFoundError: If version doesn't exist.
        """
        query = (
            select(ContentVersion)
            .where(ContentVersion.chapter_id == chapter_id)
            .where(ContentVersion.version_number == version_number)
        )
        result = await session.execute(query)
        version = result.scalar_one_or_none()

        if not version:
            raise VersionNotFoundError(chapter_id, version_number)

        return version


# Singleton instance
_chapter_service: ChapterService | None = None


def get_chapter_service() -> ChapterService:
    """Get or create singleton ChapterService instance."""
    global _chapter_service
    if _chapter_service is None:
        _chapter_service = ChapterService()
    return _chapter_service
