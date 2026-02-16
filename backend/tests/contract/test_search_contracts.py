"""
Contract tests for Search API schemas.
Verify response schemas match OpenAPI contract.
TDD RED PHASE: These tests define the contract.
"""
import pytest
from uuid import uuid4

from pydantic import ValidationError

from src.schemas.search import SearchResult, SearchResponse


class TestSearchResultContract:
    """Verify SearchResult matches OpenAPI contract."""

    def test_requires_chapter_id(self):
        """chapter_id is required per contract."""
        with pytest.raises(ValidationError):
            SearchResult(
                chapter_title="Test",
                course_id=uuid4(),
                course_title="Course",
                content_snippet="snippet",
                relevance_score=0.5,
                chapter_order=1,
                is_premium=False,
            )

    def test_requires_chapter_title(self):
        """chapter_title is required per contract."""
        with pytest.raises(ValidationError):
            SearchResult(
                chapter_id=uuid4(),
                course_id=uuid4(),
                course_title="Course",
                content_snippet="snippet",
                relevance_score=0.5,
                chapter_order=1,
                is_premium=False,
            )

    def test_requires_course_id(self):
        """course_id is required per contract."""
        with pytest.raises(ValidationError):
            SearchResult(
                chapter_id=uuid4(),
                chapter_title="Test",
                course_title="Course",
                content_snippet="snippet",
                relevance_score=0.5,
                chapter_order=1,
                is_premium=False,
            )

    def test_requires_course_title(self):
        """course_title is required per contract."""
        with pytest.raises(ValidationError):
            SearchResult(
                chapter_id=uuid4(),
                chapter_title="Test",
                course_id=uuid4(),
                content_snippet="snippet",
                relevance_score=0.5,
                chapter_order=1,
                is_premium=False,
            )

    def test_requires_content_snippet(self):
        """content_snippet is required per contract."""
        with pytest.raises(ValidationError):
            SearchResult(
                chapter_id=uuid4(),
                chapter_title="Test",
                course_id=uuid4(),
                course_title="Course",
                relevance_score=0.5,
                chapter_order=1,
                is_premium=False,
            )

    def test_requires_relevance_score(self):
        """relevance_score is required per contract."""
        with pytest.raises(ValidationError):
            SearchResult(
                chapter_id=uuid4(),
                chapter_title="Test",
                course_id=uuid4(),
                course_title="Course",
                content_snippet="snippet",
                chapter_order=1,
                is_premium=False,
            )

    def test_requires_chapter_order(self):
        """chapter_order is required per contract."""
        with pytest.raises(ValidationError):
            SearchResult(
                chapter_id=uuid4(),
                chapter_title="Test",
                course_id=uuid4(),
                course_title="Course",
                content_snippet="snippet",
                relevance_score=0.5,
                is_premium=False,
            )

    def test_requires_is_premium(self):
        """is_premium is required per contract."""
        with pytest.raises(ValidationError):
            SearchResult(
                chapter_id=uuid4(),
                chapter_title="Test",
                course_id=uuid4(),
                course_title="Course",
                content_snippet="snippet",
                relevance_score=0.5,
                chapter_order=1,
            )

    def test_relevance_score_must_be_non_negative(self):
        """relevance_score must be >= 0 per contract."""
        with pytest.raises(ValidationError):
            SearchResult(
                chapter_id=uuid4(),
                chapter_title="Test",
                course_id=uuid4(),
                course_title="Course",
                content_snippet="snippet",
                relevance_score=-1.0,
                chapter_order=1,
                is_premium=False,
            )

    def test_valid_search_result(self):
        """Valid SearchResult with all required fields."""
        result = SearchResult(
            chapter_id=uuid4(),
            chapter_title="Introduction to Variables",
            course_id=uuid4(),
            course_title="Python Fundamentals",
            content_snippet="Learn about <mark>variables</mark> and data.",
            relevance_score=0.85,
            chapter_order=2,
            is_premium=False,
        )
        assert result.chapter_title == "Introduction to Variables"
        assert result.relevance_score == 0.85
        assert "<mark>" in result.content_snippet


class TestSearchResponseContract:
    """Verify SearchResponse matches OpenAPI contract."""

    def test_requires_query(self):
        """query is required per contract."""
        with pytest.raises(ValidationError):
            SearchResponse(
                results=[],
                total_count=0,
                page=1,
                page_size=10,
            )

    def test_requires_results(self):
        """results array is required per contract."""
        with pytest.raises(ValidationError):
            SearchResponse(
                query="test",
                total_count=0,
                page=1,
                page_size=10,
            )

    def test_requires_total_count(self):
        """total_count is required per contract."""
        with pytest.raises(ValidationError):
            SearchResponse(
                query="test",
                results=[],
                page=1,
                page_size=10,
            )

    def test_requires_page(self):
        """page is required per contract."""
        with pytest.raises(ValidationError):
            SearchResponse(
                query="test",
                results=[],
                total_count=0,
                page_size=10,
            )

    def test_requires_page_size(self):
        """page_size is required per contract."""
        with pytest.raises(ValidationError):
            SearchResponse(
                query="test",
                results=[],
                total_count=0,
                page=1,
            )

    def test_message_is_optional(self):
        """message field is optional and defaults to None."""
        response = SearchResponse(
            query="test",
            results=[],
            total_count=0,
            page=1,
            page_size=10,
        )
        assert response.message is None

    def test_empty_results_with_message(self):
        """Empty results can include a helpful message."""
        response = SearchResponse(
            query="nonexistent",
            results=[],
            total_count=0,
            page=1,
            page_size=10,
            message="No results found for 'nonexistent'. Try different keywords.",
        )
        assert response.total_count == 0
        assert len(response.results) == 0
        assert "No results found" in response.message

    def test_pagination_defaults(self):
        """Pagination defaults: page=1, page_size within 1-50 range."""
        response = SearchResponse(
            query="test",
            results=[],
            total_count=0,
            page=1,
            page_size=10,
        )
        assert response.page == 1
        assert response.page_size == 10

    def test_page_size_max_50(self):
        """page_size cannot exceed 50."""
        with pytest.raises(ValidationError):
            SearchResponse(
                query="test",
                results=[],
                total_count=0,
                page=1,
                page_size=51,
            )

    def test_valid_response_with_results(self):
        """Valid SearchResponse with results."""
        result = SearchResult(
            chapter_id=uuid4(),
            chapter_title="Variables",
            course_id=uuid4(),
            course_title="Python",
            content_snippet="<mark>variables</mark> store data",
            relevance_score=0.9,
            chapter_order=2,
            is_premium=False,
        )
        response = SearchResponse(
            query="variables",
            results=[result],
            total_count=1,
            page=1,
            page_size=10,
        )
        assert len(response.results) == 1
        assert response.query == "variables"
