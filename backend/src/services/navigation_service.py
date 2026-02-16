"""
NavigationService — handles chapter navigation logic.
Phase 1: Deterministic queries based on chapter order, zero LLM calls.
"""
import logging
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.chapter import Chapter
from src.models.course import Course
from src.models.user_position import UserPosition
from src.schemas.navigation import (
    ChapterMetadata,
    compute_is_locked,
)

logger = logging.getLogger(__name__)


class ChapterNotFoundError(Exception):
    """Chapter not found in navigation context."""

    def __init__(self, chapter_id: UUID):
        super().__init__(f"Chapter not found: {chapter_id}")
        self.chapter_id = chapter_id


class CourseNotFoundError(Exception):
    """Course not found in navigation context."""

    def __init__(self, course_id: UUID):
        super().__init__(f"Course not found: {course_id}")
        self.course_id = course_id


class UserNotFoundError(Exception):
    """User position not found."""

    def __init__(self, user_id: UUID):
        super().__init__(f"User not found: {user_id}")
        self.user_id = user_id


class NavigationService:
    """Service for chapter navigation operations."""

    async def get_next_chapter(
        self,
        session: AsyncSession,
        chapter_id: UUID,
        user_tier: str | None = None,
    ) -> ChapterMetadata | None:
        """
        Get the next chapter in sequence after the given chapter.

        Args:
            session: Database session.
            chapter_id: Current chapter UUID.
            user_tier: User's subscription tier for lock computation.

        Returns:
            ChapterMetadata for the next chapter, or None if at last chapter.

        Raises:
            ChapterNotFoundError: If chapter_id doesn't exist.
        """
        # Get current chapter
        current = await self._get_chapter(session, chapter_id)

        # Query next chapter by order
        query = (
            select(Chapter)
            .where(Chapter.course_id == current.course_id)
            .where(Chapter.order > current.order)
            .order_by(Chapter.order.asc())
            .limit(1)
        )
        result = await session.execute(query)
        next_chapter = result.scalar_one_or_none()

        if next_chapter is None:
            return None

        return ChapterMetadata(
            id=next_chapter.id,
            title=next_chapter.title,
            order=next_chapter.order,
            is_locked=compute_is_locked(next_chapter.is_premium, user_tier),
        )

    async def get_previous_chapter(
        self,
        session: AsyncSession,
        chapter_id: UUID,
        user_tier: str | None = None,
    ) -> ChapterMetadata | None:
        """
        Get the previous chapter in sequence before the given chapter.

        Args:
            session: Database session.
            chapter_id: Current chapter UUID.
            user_tier: User's subscription tier for lock computation.

        Returns:
            ChapterMetadata for the previous chapter, or None if at first chapter.

        Raises:
            ChapterNotFoundError: If chapter_id doesn't exist.
        """
        # Get current chapter
        current = await self._get_chapter(session, chapter_id)

        # Query previous chapter by order
        query = (
            select(Chapter)
            .where(Chapter.course_id == current.course_id)
            .where(Chapter.order < current.order)
            .order_by(Chapter.order.desc())
            .limit(1)
        )
        result = await session.execute(query)
        prev_chapter = result.scalar_one_or_none()

        if prev_chapter is None:
            return None

        return ChapterMetadata(
            id=prev_chapter.id,
            title=prev_chapter.title,
            order=prev_chapter.order,
            is_locked=compute_is_locked(prev_chapter.is_premium, user_tier),
        )

    async def get_toc(
        self,
        session: AsyncSession,
        course_id: UUID,
        user_tier: str | None = None,
        user_id: UUID | None = None,
    ) -> dict:
        """
        Get table of contents for a course.

        Args:
            session: Database session.
            course_id: Course UUID.
            user_tier: User's subscription tier for lock computation.
            user_id: User UUID for completion status (None = unauthenticated).

        Returns:
            Dict with course info and chapter list.

        Raises:
            CourseNotFoundError: If course_id doesn't exist.
        """
        # Verify course exists
        course_query = select(Course).where(Course.id == course_id)
        course_result = await session.execute(course_query)
        course = course_result.scalar_one_or_none()

        if course is None:
            raise CourseNotFoundError(course_id)

        # Get all chapters ordered
        chapters_query = (
            select(Chapter)
            .where(Chapter.course_id == course_id)
            .order_by(Chapter.order.asc())
        )
        chapters_result = await session.execute(chapters_query)
        chapters = chapters_result.scalars().all()

        # Build TOC chapters
        toc_chapters = []
        for ch in chapters:
            toc_chapters.append({
                "id": ch.id,
                "title": ch.title,
                "order": ch.order,
                "is_locked": compute_is_locked(ch.is_premium, user_tier),
                "is_completed": None,  # Phase 1: no progress tracking yet
            })

        completed_count = None
        if user_id is not None:
            # For authenticated users, is_completed defaults to False
            # (actual progress tracking comes in feature 005)
            for ch_data in toc_chapters:
                ch_data["is_completed"] = False
            completed_count = 0

        return {
            "course_id": course.id,
            "course_title": course.title,
            "chapters": toc_chapters,
            "total_chapters": len(chapters),
            "completed_count": completed_count,
        }

    async def get_current_chapter(
        self,
        session: AsyncSession,
        user_id: UUID,
        user_tier: str | None = None,
        course_id: UUID | None = None,
    ) -> dict:
        """
        Get user's current learning position.

        Args:
            session: Database session.
            user_id: User UUID.
            user_tier: User's subscription tier for lock computation.
            course_id: Optional specific course (uses most recent if None).

        Returns:
            Dict with course info and current chapter metadata.

        Raises:
            UserNotFoundError: If no position found for user.
        """
        # Build position query
        query = select(UserPosition).where(UserPosition.user_id == user_id)

        if course_id is not None:
            query = query.where(UserPosition.course_id == course_id)
        else:
            query = query.order_by(UserPosition.last_accessed.desc())

        query = query.limit(1)

        result = await session.execute(query)
        position = result.scalar_one_or_none()

        if position is None:
            # New user — try to return first chapter of first course
            if course_id is not None:
                return await self._first_chapter_fallback(
                    session, course_id, user_tier
                )
            raise UserNotFoundError(user_id)

        # Get the course
        course_query = select(Course).where(Course.id == position.course_id)
        course_result = await session.execute(course_query)
        course = course_result.scalar_one_or_none()

        if course is None:
            raise CourseNotFoundError(position.course_id)

        # Get current chapter (may be None if deleted)
        if position.current_chapter_id is not None:
            chapter_query = select(Chapter).where(
                Chapter.id == position.current_chapter_id
            )
            chapter_result = await session.execute(chapter_query)
            chapter = chapter_result.scalar_one_or_none()
        else:
            chapter = None

        # Fallback to first chapter if current was deleted
        if chapter is None:
            first_query = (
                select(Chapter)
                .where(Chapter.course_id == position.course_id)
                .order_by(Chapter.order.asc())
                .limit(1)
            )
            first_result = await session.execute(first_query)
            chapter = first_result.scalar_one_or_none()

        if chapter is None:
            raise CourseNotFoundError(position.course_id)

        return {
            "course_id": course.id,
            "course_title": course.title,
            "current_chapter": ChapterMetadata(
                id=chapter.id,
                title=chapter.title,
                order=chapter.order,
                is_locked=compute_is_locked(chapter.is_premium, user_tier),
            ),
            "last_accessed": position.last_accessed,
        }

    async def _first_chapter_fallback(
        self,
        session: AsyncSession,
        course_id: UUID,
        user_tier: str | None,
    ) -> dict:
        """Return first chapter of a course for new users."""
        course_query = select(Course).where(Course.id == course_id)
        course_result = await session.execute(course_query)
        course = course_result.scalar_one_or_none()

        if course is None:
            raise CourseNotFoundError(course_id)

        first_query = (
            select(Chapter)
            .where(Chapter.course_id == course_id)
            .order_by(Chapter.order.asc())
            .limit(1)
        )
        first_result = await session.execute(first_query)
        chapter = first_result.scalar_one_or_none()

        if chapter is None:
            raise CourseNotFoundError(course_id)

        from datetime import datetime, timezone

        return {
            "course_id": course.id,
            "course_title": course.title,
            "current_chapter": ChapterMetadata(
                id=chapter.id,
                title=chapter.title,
                order=chapter.order,
                is_locked=compute_is_locked(chapter.is_premium, user_tier),
            ),
            "last_accessed": datetime.now(timezone.utc),
        }

    async def _get_chapter(
        self, session: AsyncSession, chapter_id: UUID
    ) -> Chapter:
        """Get chapter by ID or raise ChapterNotFoundError."""
        query = select(Chapter).where(Chapter.id == chapter_id)
        result = await session.execute(query)
        chapter = result.scalar_one_or_none()

        if chapter is None:
            raise ChapterNotFoundError(chapter_id)

        return chapter


# Singleton instance
_navigation_service: NavigationService | None = None


def get_navigation_service() -> NavigationService:
    """Get or create singleton NavigationService instance."""
    global _navigation_service
    if _navigation_service is None:
        _navigation_service = NavigationService()
    return _navigation_service
