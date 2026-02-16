"""
Unit tests for NavigationService.
Tests use mocked AsyncSession to isolate service logic.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4, UUID
from datetime import datetime, timezone

from src.services.navigation_service import (
    NavigationService,
    ChapterNotFoundError,
    CourseNotFoundError,
    UserNotFoundError,
)
from src.schemas.navigation import ChapterMetadata, compute_is_locked


# --- Helpers ---


def _make_chapter(
    course_id: UUID | None = None,
    order: int = 1,
    is_premium: bool = False,
    title: str = "Chapter",
    chapter_id: UUID | None = None,
):
    """Create a mock Chapter object."""
    ch = MagicMock()
    ch.id = chapter_id or uuid4()
    ch.course_id = course_id or uuid4()
    ch.title = f"{title} {order}"
    ch.order = order
    ch.is_premium = is_premium
    ch.content_path = None
    return ch


def _make_course(course_id: UUID | None = None, title: str = "Test Course"):
    """Create a mock Course object."""
    course = MagicMock()
    course.id = course_id or uuid4()
    course.title = title
    return course


def _make_position(
    user_id: UUID,
    course_id: UUID,
    chapter_id: UUID | None = None,
    last_accessed: datetime | None = None,
):
    """Create a mock UserPosition object."""
    pos = MagicMock()
    pos.user_id = user_id
    pos.course_id = course_id
    pos.current_chapter_id = chapter_id
    pos.last_accessed = last_accessed or datetime.now(timezone.utc)
    return pos


def _mock_session_scalar(session: AsyncMock, return_value):
    """Configure mock session to return a scalar value from execute."""
    result = MagicMock()
    result.scalar_one_or_none.return_value = return_value
    session.execute.return_value = result
    return session


def _mock_session_scalars(session: AsyncMock, return_values: list):
    """Configure mock session to return scalars().all() from execute."""
    result = MagicMock()
    scalars = MagicMock()
    scalars.all.return_value = return_values
    result.scalars.return_value = scalars
    session.execute.return_value = result
    return session


# --- US1: get_next_chapter ---


class TestGetNextChapter:
    """Unit tests for NavigationService.get_next_chapter()."""

    @pytest.fixture
    def service(self):
        return NavigationService()

    @pytest.fixture
    def session(self):
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_returns_next_chapter_by_order(self, service, session):
        """get_next_chapter returns the next chapter ordered by order ASC."""
        course_id = uuid4()
        ch1 = _make_chapter(course_id=course_id, order=1)
        ch2 = _make_chapter(course_id=course_id, order=2, title="Next Chapter")

        # First call: _get_chapter (current chapter)
        # Second call: query for next chapter
        result_current = MagicMock()
        result_current.scalar_one_or_none.return_value = ch1

        result_next = MagicMock()
        result_next.scalar_one_or_none.return_value = ch2

        session.execute = AsyncMock(side_effect=[result_current, result_next])

        next_ch = await service.get_next_chapter(session, ch1.id)

        assert next_ch is not None
        assert next_ch.id == ch2.id
        assert next_ch.order == 2

    @pytest.mark.asyncio
    async def test_returns_none_for_last_chapter(self, service, session):
        """get_next_chapter returns None when at last chapter."""
        course_id = uuid4()
        ch_last = _make_chapter(course_id=course_id, order=10)

        result_current = MagicMock()
        result_current.scalar_one_or_none.return_value = ch_last

        result_next = MagicMock()
        result_next.scalar_one_or_none.return_value = None

        session.execute = AsyncMock(side_effect=[result_current, result_next])

        next_ch = await service.get_next_chapter(session, ch_last.id)
        assert next_ch is None

    @pytest.mark.asyncio
    async def test_raises_for_invalid_chapter_id(self, service, session):
        """get_next_chapter raises ChapterNotFoundError for invalid ID."""
        result = MagicMock()
        result.scalar_one_or_none.return_value = None
        session.execute = AsyncMock(return_value=result)

        with pytest.raises(ChapterNotFoundError):
            await service.get_next_chapter(session, uuid4())

    @pytest.mark.asyncio
    async def test_computes_is_locked_for_premium_unauthenticated(
        self, service, session
    ):
        """Premium next chapter is locked when user is unauthenticated."""
        course_id = uuid4()
        ch1 = _make_chapter(course_id=course_id, order=1)
        ch2 = _make_chapter(
            course_id=course_id, order=2, is_premium=True
        )

        result_current = MagicMock()
        result_current.scalar_one_or_none.return_value = ch1
        result_next = MagicMock()
        result_next.scalar_one_or_none.return_value = ch2

        session.execute = AsyncMock(side_effect=[result_current, result_next])

        next_ch = await service.get_next_chapter(session, ch1.id, user_tier=None)
        assert next_ch is not None
        assert next_ch.is_locked is True

    @pytest.mark.asyncio
    async def test_computes_is_locked_for_premium_authorized(
        self, service, session
    ):
        """Premium next chapter is unlocked for premium user."""
        course_id = uuid4()
        ch1 = _make_chapter(course_id=course_id, order=1)
        ch2 = _make_chapter(
            course_id=course_id, order=2, is_premium=True
        )

        result_current = MagicMock()
        result_current.scalar_one_or_none.return_value = ch1
        result_next = MagicMock()
        result_next.scalar_one_or_none.return_value = ch2

        session.execute = AsyncMock(side_effect=[result_current, result_next])

        next_ch = await service.get_next_chapter(
            session, ch1.id, user_tier="premium"
        )
        assert next_ch is not None
        assert next_ch.is_locked is False


# --- US2: get_previous_chapter ---


class TestGetPreviousChapter:
    """Unit tests for NavigationService.get_previous_chapter()."""

    @pytest.fixture
    def service(self):
        return NavigationService()

    @pytest.fixture
    def session(self):
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_returns_previous_chapter_by_order(self, service, session):
        """get_previous_chapter returns previous chapter by order DESC."""
        course_id = uuid4()
        ch1 = _make_chapter(course_id=course_id, order=1, title="Prev")
        ch2 = _make_chapter(course_id=course_id, order=2)

        result_current = MagicMock()
        result_current.scalar_one_or_none.return_value = ch2
        result_prev = MagicMock()
        result_prev.scalar_one_or_none.return_value = ch1

        session.execute = AsyncMock(side_effect=[result_current, result_prev])

        prev_ch = await service.get_previous_chapter(session, ch2.id)
        assert prev_ch is not None
        assert prev_ch.id == ch1.id
        assert prev_ch.order == 1

    @pytest.mark.asyncio
    async def test_returns_none_for_first_chapter(self, service, session):
        """get_previous_chapter returns None when at first chapter."""
        course_id = uuid4()
        ch_first = _make_chapter(course_id=course_id, order=1)

        result_current = MagicMock()
        result_current.scalar_one_or_none.return_value = ch_first
        result_prev = MagicMock()
        result_prev.scalar_one_or_none.return_value = None

        session.execute = AsyncMock(side_effect=[result_current, result_prev])

        prev_ch = await service.get_previous_chapter(session, ch_first.id)
        assert prev_ch is None

    @pytest.mark.asyncio
    async def test_raises_for_invalid_chapter_id(self, service, session):
        """get_previous_chapter raises ChapterNotFoundError for invalid ID."""
        result = MagicMock()
        result.scalar_one_or_none.return_value = None
        session.execute = AsyncMock(return_value=result)

        with pytest.raises(ChapterNotFoundError):
            await service.get_previous_chapter(session, uuid4())

    @pytest.mark.asyncio
    async def test_computes_is_locked_for_premium(self, service, session):
        """Premium previous chapter shows correct lock status."""
        course_id = uuid4()
        ch1 = _make_chapter(course_id=course_id, order=1, is_premium=True)
        ch2 = _make_chapter(course_id=course_id, order=2)

        result_current = MagicMock()
        result_current.scalar_one_or_none.return_value = ch2
        result_prev = MagicMock()
        result_prev.scalar_one_or_none.return_value = ch1

        session.execute = AsyncMock(side_effect=[result_current, result_prev])

        prev_ch = await service.get_previous_chapter(
            session, ch2.id, user_tier="free"
        )
        assert prev_ch is not None
        assert prev_ch.is_locked is True


# --- US3: get_toc ---


class TestGetTOC:
    """Unit tests for NavigationService.get_toc()."""

    @pytest.fixture
    def service(self):
        return NavigationService()

    @pytest.fixture
    def session(self):
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_returns_all_chapters_ordered(self, service, session):
        """get_toc returns all chapters in order."""
        course_id = uuid4()
        course = _make_course(course_id=course_id)
        ch1 = _make_chapter(course_id=course_id, order=1)
        ch2 = _make_chapter(course_id=course_id, order=2)
        ch3 = _make_chapter(course_id=course_id, order=3)

        # First: course query
        result_course = MagicMock()
        result_course.scalar_one_or_none.return_value = course

        # Second: chapters query
        result_chapters = MagicMock()
        scalars = MagicMock()
        scalars.all.return_value = [ch1, ch2, ch3]
        result_chapters.scalars.return_value = scalars

        session.execute = AsyncMock(
            side_effect=[result_course, result_chapters]
        )

        toc = await service.get_toc(session, course_id)
        assert toc["total_chapters"] == 3
        assert len(toc["chapters"]) == 3
        assert toc["chapters"][0]["order"] == 1
        assert toc["chapters"][2]["order"] == 3

    @pytest.mark.asyncio
    async def test_computes_is_locked_per_chapter(self, service, session):
        """get_toc computes is_locked based on is_premium and user_tier."""
        course_id = uuid4()
        course = _make_course(course_id=course_id)
        ch_free = _make_chapter(course_id=course_id, order=1, is_premium=False)
        ch_premium = _make_chapter(
            course_id=course_id, order=2, is_premium=True
        )

        result_course = MagicMock()
        result_course.scalar_one_or_none.return_value = course
        result_chapters = MagicMock()
        scalars = MagicMock()
        scalars.all.return_value = [ch_free, ch_premium]
        result_chapters.scalars.return_value = scalars

        session.execute = AsyncMock(
            side_effect=[result_course, result_chapters]
        )

        toc = await service.get_toc(session, course_id, user_tier="free")
        assert toc["chapters"][0]["is_locked"] is False
        assert toc["chapters"][1]["is_locked"] is True

    @pytest.mark.asyncio
    async def test_omits_completion_for_unauthenticated(self, service, session):
        """get_toc has None is_completed for unauthenticated."""
        course_id = uuid4()
        course = _make_course(course_id=course_id)
        ch = _make_chapter(course_id=course_id, order=1)

        result_course = MagicMock()
        result_course.scalar_one_or_none.return_value = course
        result_chapters = MagicMock()
        scalars = MagicMock()
        scalars.all.return_value = [ch]
        result_chapters.scalars.return_value = scalars

        session.execute = AsyncMock(
            side_effect=[result_course, result_chapters]
        )

        toc = await service.get_toc(session, course_id, user_id=None)
        assert toc["chapters"][0]["is_completed"] is None
        assert toc["completed_count"] is None

    @pytest.mark.asyncio
    async def test_includes_completion_for_authenticated(self, service, session):
        """get_toc has is_completed=False for authenticated user (Phase 1)."""
        course_id = uuid4()
        user_id = uuid4()
        course = _make_course(course_id=course_id)
        ch = _make_chapter(course_id=course_id, order=1)

        result_course = MagicMock()
        result_course.scalar_one_or_none.return_value = course
        result_chapters = MagicMock()
        scalars = MagicMock()
        scalars.all.return_value = [ch]
        result_chapters.scalars.return_value = scalars

        session.execute = AsyncMock(
            side_effect=[result_course, result_chapters]
        )

        toc = await service.get_toc(
            session, course_id, user_id=user_id
        )
        assert toc["chapters"][0]["is_completed"] is False
        assert toc["completed_count"] == 0

    @pytest.mark.asyncio
    async def test_raises_for_invalid_course_id(self, service, session):
        """get_toc raises CourseNotFoundError for invalid course."""
        result = MagicMock()
        result.scalar_one_or_none.return_value = None
        session.execute = AsyncMock(return_value=result)

        with pytest.raises(CourseNotFoundError):
            await service.get_toc(session, uuid4())


# --- US4: get_current_chapter ---


class TestGetCurrentChapter:
    """Unit tests for NavigationService.get_current_chapter()."""

    @pytest.fixture
    def service(self):
        return NavigationService()

    @pytest.fixture
    def session(self):
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_returns_correct_position(self, service, session):
        """get_current_chapter returns correct position for known user."""
        user_id = uuid4()
        course_id = uuid4()
        chapter_id = uuid4()
        course = _make_course(course_id=course_id, title="Python 101")
        chapter = _make_chapter(
            course_id=course_id, order=7, chapter_id=chapter_id
        )
        position = _make_position(
            user_id=user_id,
            course_id=course_id,
            chapter_id=chapter_id,
        )

        # Calls: position query, course query, chapter query
        result_pos = MagicMock()
        result_pos.scalar_one_or_none.return_value = position
        result_course = MagicMock()
        result_course.scalar_one_or_none.return_value = course
        result_chapter = MagicMock()
        result_chapter.scalar_one_or_none.return_value = chapter

        session.execute = AsyncMock(
            side_effect=[result_pos, result_course, result_chapter]
        )

        result = await service.get_current_chapter(session, user_id)
        assert result["course_id"] == course_id
        assert result["course_title"] == "Python 101"
        assert result["current_chapter"].id == chapter_id
        assert result["current_chapter"].order == 7

    @pytest.mark.asyncio
    async def test_returns_first_chapter_for_new_user_with_course_id(
        self, service, session
    ):
        """New user with specific course_id gets first chapter."""
        user_id = uuid4()
        course_id = uuid4()
        course = _make_course(course_id=course_id)
        first_ch = _make_chapter(course_id=course_id, order=1)

        # Position query returns None, then first_chapter_fallback
        result_pos = MagicMock()
        result_pos.scalar_one_or_none.return_value = None
        result_course = MagicMock()
        result_course.scalar_one_or_none.return_value = course
        result_first = MagicMock()
        result_first.scalar_one_or_none.return_value = first_ch

        session.execute = AsyncMock(
            side_effect=[result_pos, result_course, result_first]
        )

        result = await service.get_current_chapter(
            session, user_id, course_id=course_id
        )
        assert result["current_chapter"].order == 1

    @pytest.mark.asyncio
    async def test_raises_for_invalid_user_no_course(self, service, session):
        """get_current_chapter raises UserNotFoundError when no position and no course_id."""
        result = MagicMock()
        result.scalar_one_or_none.return_value = None
        session.execute = AsyncMock(return_value=result)

        with pytest.raises(UserNotFoundError):
            await service.get_current_chapter(session, uuid4())


# --- compute_is_locked helper ---


class TestComputeIsLocked:
    """Unit tests for compute_is_locked() helper."""

    def test_free_content_never_locked(self):
        """Non-premium chapters are never locked."""
        assert compute_is_locked(False, None) is False
        assert compute_is_locked(False, "free") is False
        assert compute_is_locked(False, "premium") is False

    def test_premium_locked_for_unauthenticated(self):
        """Premium chapters locked for unauthenticated (None tier)."""
        assert compute_is_locked(True, None) is True

    def test_premium_locked_for_free_tier(self):
        """Premium chapters locked for free tier."""
        assert compute_is_locked(True, "free") is True

    def test_premium_unlocked_for_premium_tier(self):
        """Premium chapters unlocked for premium tier."""
        assert compute_is_locked(True, "premium") is False

    def test_premium_unlocked_for_pro_tier(self):
        """Premium chapters unlocked for pro tier."""
        assert compute_is_locked(True, "pro") is False

    def test_premium_unlocked_for_team_tier(self):
        """Premium chapters unlocked for team tier."""
        assert compute_is_locked(True, "team") is False

    def test_case_insensitive_tier(self):
        """Tier comparison is case-insensitive."""
        assert compute_is_locked(True, "PREMIUM") is False
        assert compute_is_locked(True, "Pro") is False
        assert compute_is_locked(True, "Team") is False
