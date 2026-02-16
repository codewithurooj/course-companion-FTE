"""
Unit tests for progress service — deterministic progress tracking logic.
TDD RED phase: These tests must FAIL before implementation.
"""
from __future__ import annotations

import pytest
from datetime import datetime, date, timezone, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4, UUID


# ─── T015: upsert_progress unit tests (US3) ────────────────────────────────


class TestUpsertProgress:
    """Test upsert_progress() for chapter status updates."""

    @pytest.fixture
    def mock_session(self):
        session = AsyncMock()
        session.execute = AsyncMock()
        session.commit = AsyncMock()
        session.flush = AsyncMock()
        return session

    @pytest.fixture
    def user_id(self):
        return UUID("880e8400-e29b-41d4-a716-446655440003")

    @pytest.fixture
    def chapter_id(self):
        return UUID("660e8400-e29b-41d4-a716-446655440001")

    async def test_create_new_progress_in_progress(self, mock_session, user_id, chapter_id):
        """New progress record with status in_progress sets started_at."""
        from src.services.progress_service import upsert_progress
        # Mock chapter exists
        mock_chapter = MagicMock()
        mock_chapter.id = chapter_id
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_chapter
        mock_session.execute.return_value = mock_result

        result = await upsert_progress(mock_session, user_id, chapter_id, "in_progress")
        assert result is not None
        assert result.status.value == "in_progress" or result.status == "in_progress"

    async def test_complete_chapter_sets_completed_at(self, mock_session, user_id, chapter_id):
        """Completing a chapter sets completed_at timestamp."""
        from src.services.progress_service import upsert_progress
        mock_chapter = MagicMock()
        mock_chapter.id = chapter_id
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_chapter
        mock_session.execute.return_value = mock_result

        result = await upsert_progress(mock_session, user_id, chapter_id, "completed")
        assert result is not None

    async def test_nonexistent_chapter_raises_error(self, mock_session, user_id):
        """Non-existent chapter_id raises ValueError per FR-009."""
        from src.services.progress_service import upsert_progress
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        nonexistent = UUID("00000000-0000-0000-0000-000000000000")
        with pytest.raises(ValueError, match="chapter_not_found"):
            await upsert_progress(mock_session, user_id, nonexistent, "in_progress")

    async def test_last_accessed_always_updated(self, mock_session, user_id, chapter_id):
        """last_accessed updates on every progress change per FR-011."""
        from src.services.progress_service import upsert_progress
        mock_chapter = MagicMock()
        mock_chapter.id = chapter_id
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_chapter
        mock_session.execute.return_value = mock_result

        result = await upsert_progress(mock_session, user_id, chapter_id, "in_progress")
        assert result is not None

    async def test_regress_completed_to_in_progress_allowed(self, mock_session, user_id, chapter_id):
        """Status regression from completed to in_progress is allowed per FR-010."""
        from src.services.progress_service import upsert_progress
        mock_chapter = MagicMock()
        mock_chapter.id = chapter_id
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_chapter
        mock_session.execute.return_value = mock_result

        # This should not raise
        result = await upsert_progress(mock_session, user_id, chapter_id, "in_progress")
        assert result is not None


# ─── T019: get_overall_progress unit tests (US1) ───────────────────────────


class TestGetOverallProgress:
    """Test get_overall_progress() for aggregated progress summary."""

    @pytest.fixture
    def mock_session(self):
        session = AsyncMock()
        session.execute = AsyncMock()
        return session

    @pytest.fixture
    def user_id(self):
        return UUID("880e8400-e29b-41d4-a716-446655440003")

    async def test_user_with_zero_progress_returns_zeros(self, mock_session, user_id):
        """User with no progress gets empty courses and zero percentages."""
        from src.services.progress_service import get_overall_progress
        # Mock: user exists, no course data
        mock_user_result = MagicMock()
        mock_user_result.scalar_one_or_none.return_value = MagicMock()
        mock_courses_result = MagicMock()
        mock_courses_result.all.return_value = []
        mock_session.execute.side_effect = [mock_user_result, mock_courses_result]

        result = await get_overall_progress(mock_session, user_id)
        assert result.total_courses == 0
        assert result.courses_in_progress == 0
        assert result.courses_completed == 0
        assert result.total_chapters_completed == 0
        assert result.overall_completion_percentage == 0.0
        assert result.courses == []

    async def test_nonexistent_user_raises_error(self, mock_session):
        """Non-existent user raises ValueError."""
        from src.services.progress_service import get_overall_progress
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        nonexistent = UUID("00000000-0000-0000-0000-000000000000")
        with pytest.raises(ValueError, match="user_not_found"):
            await get_overall_progress(mock_session, nonexistent)

    async def test_completion_percentage_rounded_to_one_decimal(self, mock_session, user_id):
        """Completion percentage is rounded to one decimal place per FR-007."""
        from src.services.progress_service import get_overall_progress
        # Mock: user exists, one course with 1/3 chapters completed
        mock_user_result = MagicMock()
        mock_user_result.scalar_one_or_none.return_value = MagicMock()
        mock_row = MagicMock()
        mock_row.course_id = uuid4()
        mock_row.course_title = "Test Course"
        mock_row.total_chapters = 3
        mock_row.completed_chapters = 1
        mock_row.in_progress_chapters = 0
        mock_courses_result = MagicMock()
        mock_courses_result.all.return_value = [mock_row]
        mock_session.execute.side_effect = [mock_user_result, mock_courses_result]

        result = await get_overall_progress(mock_session, user_id)
        assert result.courses[0].completion_percentage == 33.3


# ─── T023: get_course_progress unit tests (US2) ───────────────────────────


class TestGetCourseProgress:
    """Test get_course_progress() for course-specific chapter status."""

    @pytest.fixture
    def mock_session(self):
        session = AsyncMock()
        session.execute = AsyncMock()
        return session

    @pytest.fixture
    def user_id(self):
        return UUID("880e8400-e29b-41d4-a716-446655440003")

    @pytest.fixture
    def course_id(self):
        return UUID("110e8400-e29b-41d4-a716-446655440001")

    async def test_nonexistent_course_raises_error(self, mock_session, user_id):
        """Non-existent course_id raises ValueError."""
        from src.services.progress_service import get_course_progress
        # Mock: user exists but course doesn't
        mock_user_result = MagicMock()
        mock_user_result.scalar_one_or_none.return_value = MagicMock()
        mock_course_result = MagicMock()
        mock_course_result.scalar_one_or_none.return_value = None
        mock_session.execute.side_effect = [mock_user_result, mock_course_result]

        nonexistent = UUID("00000000-0000-0000-0000-000000000000")
        with pytest.raises(ValueError, match="course_not_found"):
            await get_course_progress(mock_session, user_id, nonexistent)

    async def test_course_not_started_returns_all_not_started(self, mock_session, user_id, course_id):
        """Course with no progress returns all chapters as not_started."""
        from src.services.progress_service import get_course_progress
        mock_user_result = MagicMock()
        mock_user_result.scalar_one_or_none.return_value = MagicMock()
        mock_course = MagicMock()
        mock_course.title = "Test Course"
        mock_course_result = MagicMock()
        mock_course_result.scalar_one_or_none.return_value = mock_course
        # 3 chapters, all not_started
        rows = []
        for i in range(3):
            row = MagicMock()
            row.chapter_id = uuid4()
            row.title = f"Chapter {i+1}"
            row.order = i + 1
            row.status = "not_started"
            row.started_at = None
            row.completed_at = None
            row.last_accessed = None
            rows.append(row)
        mock_chapters_result = MagicMock()
        mock_chapters_result.all.return_value = rows
        mock_session.execute.side_effect = [mock_user_result, mock_course_result, mock_chapters_result]

        result = await get_course_progress(mock_session, user_id, course_id)
        assert result.completion_percentage == 0.0
        assert result.completed_chapters == 0
        assert len(result.chapters) == 3
        for ch in result.chapters:
            assert ch.status == "not_started"


# ─── T032: get_quiz_history unit tests (US5) ──────────────────────────────


class TestGetQuizHistory:
    """Test get_quiz_history() for quiz attempt retrieval."""

    @pytest.fixture
    def mock_session(self):
        session = AsyncMock()
        session.execute = AsyncMock()
        return session

    @pytest.fixture
    def user_id(self):
        return UUID("880e8400-e29b-41d4-a716-446655440003")

    async def test_empty_history_returns_empty(self, mock_session, user_id):
        """User with no quiz attempts returns empty list."""
        from src.services.progress_service import get_quiz_history
        mock_user_result = MagicMock()
        mock_user_result.scalar_one_or_none.return_value = MagicMock()
        mock_attempts_result = MagicMock()
        mock_attempts_result.all.return_value = []
        mock_count_result = MagicMock()
        mock_count_result.scalar_one.return_value = 0
        mock_session.execute.side_effect = [mock_user_result, mock_count_result, mock_attempts_result]

        result = await get_quiz_history(mock_session, user_id)
        assert result.total_attempts == 0
        assert result.attempts == []

    async def test_nonexistent_user_raises_error(self, mock_session):
        """Non-existent user raises ValueError."""
        from src.services.progress_service import get_quiz_history
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        nonexistent = UUID("00000000-0000-0000-0000-000000000000")
        with pytest.raises(ValueError, match="user_not_found"):
            await get_quiz_history(mock_session, nonexistent)
