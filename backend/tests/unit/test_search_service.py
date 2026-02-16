"""
Unit tests for SearchService.
TDD RED PHASE: Tests for full-text search logic.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4, UUID

from src.services.search_service import SearchService, get_search_service


# Fixture UUIDs
COURSE_ID = uuid4()
CHAPTER_ID_1 = uuid4()
CHAPTER_ID_2 = uuid4()


def _make_search_row(
    chapter_id=None,
    chapter_title="Test Chapter",
    course_id=None,
    course_title="Test Course",
    snippet="Test <mark>content</mark>",
    rank=0.5,
    order=1,
    is_premium=False,
):
    """Create a mock DB row for search results."""
    row = MagicMock()
    row.chapter_id = chapter_id or uuid4()
    row.chapter_title = chapter_title
    row.course_id = course_id or COURSE_ID
    row.course_title = course_title
    row.snippet = snippet
    row.rank = rank
    row.order = order
    row.is_premium = is_premium
    # Make row subscriptable for _mapping access
    row._mapping = {
        "chapter_id": row.chapter_id,
        "chapter_title": row.chapter_title,
        "course_id": row.course_id,
        "course_title": row.course_title,
        "snippet": row.snippet,
        "rank": row.rank,
        "order": row.order,
        "is_premium": row.is_premium,
    }
    return row


class TestSearchServiceSearch:
    """Unit tests for SearchService.search() method."""

    @pytest.mark.asyncio
    async def test_search_returns_matching_results(self):
        """search() returns results matching the query."""
        service = SearchService()
        session = AsyncMock()

        row = _make_search_row(
            chapter_title="Introduction to Variables",
            snippet="Learn about <mark>variables</mark>",
            rank=0.85,
        )

        # Mock count query
        count_result = MagicMock()
        count_result.scalar_one.return_value = 1

        # Mock search query
        search_result = MagicMock()
        search_result.fetchall.return_value = [row]

        session.execute = AsyncMock(side_effect=[count_result, search_result])

        result = await service.search(session, query="variables")

        assert result["total_count"] == 1
        assert len(result["results"]) == 1
        assert result["results"][0]["chapter_title"] == "Introduction to Variables"
        assert result["results"][0]["relevance_score"] == 0.85

    @pytest.mark.asyncio
    async def test_search_returns_empty_for_no_matches(self):
        """search() returns empty list when no matches found."""
        service = SearchService()
        session = AsyncMock()

        count_result = MagicMock()
        count_result.scalar_one.return_value = 0

        search_result = MagicMock()
        search_result.fetchall.return_value = []

        session.execute = AsyncMock(side_effect=[count_result, search_result])

        result = await service.search(session, query="nonexistent_xyz")

        assert result["total_count"] == 0
        assert len(result["results"]) == 0
        assert result["message"] is not None
        assert "No results found" in result["message"]

    @pytest.mark.asyncio
    async def test_search_truncates_query_to_200_chars(self):
        """search() truncates query to 200 characters."""
        service = SearchService()
        session = AsyncMock()

        count_result = MagicMock()
        count_result.scalar_one.return_value = 0
        search_result = MagicMock()
        search_result.fetchall.return_value = []
        session.execute = AsyncMock(side_effect=[count_result, search_result])

        long_query = "a" * 300
        result = await service.search(session, query=long_query)

        assert result["query"] == "a" * 200

    @pytest.mark.asyncio
    async def test_search_strips_whitespace(self):
        """search() strips leading/trailing whitespace."""
        service = SearchService()
        session = AsyncMock()

        count_result = MagicMock()
        count_result.scalar_one.return_value = 0
        search_result = MagicMock()
        search_result.fetchall.return_value = []
        session.execute = AsyncMock(side_effect=[count_result, search_result])

        result = await service.search(session, query="  variables  ")

        assert result["query"] == "variables"

    @pytest.mark.asyncio
    async def test_search_with_course_filter(self):
        """search() applies course_id filter when provided."""
        service = SearchService()
        session = AsyncMock()

        count_result = MagicMock()
        count_result.scalar_one.return_value = 0
        search_result = MagicMock()
        search_result.fetchall.return_value = []
        session.execute = AsyncMock(side_effect=[count_result, search_result])

        # Should not raise — filter is applied in query building
        result = await service.search(
            session, query="test", course_id=COURSE_ID
        )
        assert result["total_count"] == 0

    @pytest.mark.asyncio
    async def test_search_with_chapter_filter(self):
        """search() applies chapter_id filter when provided."""
        service = SearchService()
        session = AsyncMock()

        count_result = MagicMock()
        count_result.scalar_one.return_value = 0
        search_result = MagicMock()
        search_result.fetchall.return_value = []
        session.execute = AsyncMock(side_effect=[count_result, search_result])

        result = await service.search(
            session, query="test", chapter_id=CHAPTER_ID_1
        )
        assert result["total_count"] == 0

    @pytest.mark.asyncio
    async def test_search_pagination(self):
        """search() applies pagination correctly."""
        service = SearchService()
        session = AsyncMock()

        count_result = MagicMock()
        count_result.scalar_one.return_value = 15
        search_result = MagicMock()
        search_result.fetchall.return_value = [
            _make_search_row() for _ in range(5)
        ]
        session.execute = AsyncMock(side_effect=[count_result, search_result])

        result = await service.search(
            session, query="test", page=2, page_size=5
        )
        assert result["page"] == 2
        assert result["page_size"] == 5
        assert result["total_count"] == 15

    @pytest.mark.asyncio
    async def test_search_with_content_type_filter(self):
        """search() applies content_type filter when provided."""
        service = SearchService()
        session = AsyncMock()

        count_result = MagicMock()
        count_result.scalar_one.return_value = 0
        search_result = MagicMock()
        search_result.fetchall.return_value = []
        session.execute = AsyncMock(side_effect=[count_result, search_result])

        result = await service.search(
            session, query="test", content_type="quiz"
        )
        assert result["total_count"] == 0


class TestSearchServiceSingleton:
    """Tests for singleton pattern."""

    def test_get_search_service_returns_instance(self):
        """get_search_service() returns a SearchService instance."""
        service = get_search_service()
        assert isinstance(service, SearchService)

    def test_get_search_service_returns_same_instance(self):
        """get_search_service() returns the same singleton."""
        service1 = get_search_service()
        service2 = get_search_service()
        assert service1 is service2
