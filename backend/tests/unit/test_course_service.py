"""
Unit tests for CourseService.
TDD RED PHASE: These tests MUST fail initially before implementation.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4
from datetime import datetime, timezone

from src.models.course import Course
from src.models.chapter import Chapter


class TestCourseServiceListCourses:
    """Unit tests for CourseService.list_courses method."""

    @pytest.mark.asyncio
    async def test_list_courses_returns_paginated_results(self):
        """list_courses returns results with correct offset/limit."""
        from src.services.course_service import CourseService

        service = CourseService()
        mock_session = AsyncMock()

        # Create mock courses
        mock_courses = [
            MagicMock(
                id=uuid4(),
                title=f"Course {i}",
                description=f"Description {i}",
                slug=f"course-{i}",
                thumbnail_url=None,
                is_published=True,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
                chapters=[],
            )
            for i in range(5)
        ]

        # Mock the database query
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_courses
        mock_session.execute = AsyncMock(return_value=mock_result)

        # Mock count query
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 5
        mock_session.execute.side_effect = [mock_result, mock_count_result]

        result = await service.list_courses(mock_session, offset=0, limit=20)

        assert "courses" in result
        assert "pagination" in result
        assert len(result["courses"]) == 5
        assert result["pagination"]["offset"] == 0
        assert result["pagination"]["limit"] == 20
        assert result["pagination"]["total"] == 5

    @pytest.mark.asyncio
    async def test_list_courses_filters_published_only(self):
        """list_courses only returns published courses."""
        from src.services.course_service import CourseService

        service = CourseService()
        mock_session = AsyncMock()

        # Mock empty result (no published courses)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 0
        mock_session.execute = AsyncMock(side_effect=[mock_result, mock_count_result])

        result = await service.list_courses(mock_session, offset=0, limit=20)

        assert result["courses"] == []
        assert result["pagination"]["total"] == 0

    @pytest.mark.asyncio
    async def test_list_courses_calculates_chapter_counts(self):
        """list_courses calculates chapter_count, total_duration, free_count."""
        from src.services.course_service import CourseService

        service = CourseService()
        mock_session = AsyncMock()

        # Create mock course with chapters
        mock_chapter_1 = MagicMock(is_premium=False, estimated_minutes=10)
        mock_chapter_2 = MagicMock(is_premium=True, estimated_minutes=20)
        mock_chapter_3 = MagicMock(is_premium=False, estimated_minutes=15)

        mock_course = MagicMock(
            id=uuid4(),
            title="Test Course",
            description="Test",
            slug="test-course",
            thumbnail_url=None,
            is_published=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            chapters=[mock_chapter_1, mock_chapter_2, mock_chapter_3],
        )

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_course]
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 1
        mock_session.execute = AsyncMock(side_effect=[mock_result, mock_count_result])

        result = await service.list_courses(mock_session, offset=0, limit=20)

        course = result["courses"][0]
        assert course["chapter_count"] == 3
        assert course["total_duration_minutes"] == 45  # 10 + 20 + 15
        assert course["free_chapter_count"] == 2  # 2 non-premium

    @pytest.mark.asyncio
    async def test_list_courses_has_more_true_when_more_results(self):
        """has_more is True when total > offset + returned count."""
        from src.services.course_service import CourseService

        service = CourseService()
        mock_session = AsyncMock()

        mock_courses = [MagicMock(id=uuid4(), chapters=[]) for _ in range(5)]

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_courses
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 10  # Total is 10, but only 5 returned
        mock_session.execute = AsyncMock(side_effect=[mock_result, mock_count_result])

        result = await service.list_courses(mock_session, offset=0, limit=5)

        assert result["pagination"]["has_more"] is True

    @pytest.mark.asyncio
    async def test_list_courses_has_more_false_when_no_more_results(self):
        """has_more is False when all results have been returned."""
        from src.services.course_service import CourseService

        service = CourseService()
        mock_session = AsyncMock()

        mock_courses = [MagicMock(id=uuid4(), chapters=[]) for _ in range(3)]

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_courses
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 3  # Total equals returned
        mock_session.execute = AsyncMock(side_effect=[mock_result, mock_count_result])

        result = await service.list_courses(mock_session, offset=0, limit=20)

        assert result["pagination"]["has_more"] is False
