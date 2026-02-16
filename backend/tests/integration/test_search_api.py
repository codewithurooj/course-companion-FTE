"""
Integration tests for GET /search endpoint.
TDD RED PHASE: These tests verify the search API end-to-end.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4


COURSE_ID = uuid4()
CHAPTER_ID = uuid4()


@pytest.mark.asyncio
async def test_search_returns_200_with_results(client):
    """GET /search?q=variables returns 200 with matching results."""
    mock_result = {
        "query": "variables",
        "results": [
            {
                "chapter_id": CHAPTER_ID,
                "chapter_title": "Introduction to Variables",
                "course_id": COURSE_ID,
                "course_title": "Python Fundamentals",
                "content_snippet": "Learn about <mark>variables</mark>",
                "relevance_score": 0.85,
                "chapter_order": 2,
                "is_premium": False,
            }
        ],
        "total_count": 1,
        "page": 1,
        "page_size": 10,
        "message": None,
    }

    with patch("src.api.search.get_search_service") as mock_svc:
        service = MagicMock()
        service.search = AsyncMock(return_value=mock_result)
        mock_svc.return_value = service

        response = await client.get("/search", params={"q": "variables"})

    assert response.status_code == 200
    data = response.json()
    assert data["query"] == "variables"
    assert len(data["results"]) == 1
    assert data["results"][0]["chapter_title"] == "Introduction to Variables"
    assert "<mark>" in data["results"][0]["content_snippet"]


@pytest.mark.asyncio
async def test_search_with_course_filter(client):
    """GET /search?q=test&course_id=<uuid> filters by course."""
    mock_result = {
        "query": "test",
        "results": [],
        "total_count": 0,
        "page": 1,
        "page_size": 10,
        "message": "No results found for 'test'. Try different keywords.",
    }

    with patch("src.api.search.get_search_service") as mock_svc:
        service = MagicMock()
        service.search = AsyncMock(return_value=mock_result)
        mock_svc.return_value = service

        response = await client.get(
            "/search", params={"q": "test", "course_id": str(COURSE_ID)}
        )

    assert response.status_code == 200
    data = response.json()
    assert data["total_count"] == 0


@pytest.mark.asyncio
async def test_search_no_results_returns_message(client):
    """GET /search?q=nonexistent returns 200 with empty results and message."""
    mock_result = {
        "query": "nonexistent",
        "results": [],
        "total_count": 0,
        "page": 1,
        "page_size": 10,
        "message": "No results found for 'nonexistent'. Try different keywords or browse courses.",
    }

    with patch("src.api.search.get_search_service") as mock_svc:
        service = MagicMock()
        service.search = AsyncMock(return_value=mock_result)
        mock_svc.return_value = service

        response = await client.get("/search", params={"q": "nonexistent"})

    assert response.status_code == 200
    data = response.json()
    assert data["total_count"] == 0
    assert len(data["results"]) == 0
    assert "No results found" in data["message"]


@pytest.mark.asyncio
async def test_search_pagination(client):
    """GET /search?q=test&page=2&page_size=5 returns correct pagination."""
    mock_result = {
        "query": "test",
        "results": [],
        "total_count": 15,
        "page": 2,
        "page_size": 5,
        "message": None,
    }

    with patch("src.api.search.get_search_service") as mock_svc:
        service = MagicMock()
        service.search = AsyncMock(return_value=mock_result)
        mock_svc.return_value = service

        response = await client.get(
            "/search", params={"q": "test", "page": 2, "page_size": 5}
        )

    assert response.status_code == 200
    data = response.json()
    assert data["page"] == 2
    assert data["page_size"] == 5
    assert data["total_count"] == 15


@pytest.mark.asyncio
async def test_search_missing_query_returns_422(client):
    """GET /search without q param returns 422 validation error."""
    response = await client.get("/search")

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_search_db_error_returns_503(client):
    """GET /search returns 503 when database is unavailable."""
    with patch("src.api.search.get_search_service") as mock_svc:
        service = MagicMock()
        service.search = AsyncMock(side_effect=Exception("DB connection failed"))
        mock_svc.return_value = service

        response = await client.get("/search", params={"q": "test"})

    assert response.status_code == 503
    data = response.json()
    assert data["error"] == "service_unavailable"


@pytest.mark.asyncio
async def test_search_content_type_filter(client):
    """GET /search?q=python&content_type=quiz filters by content type."""
    mock_result = {
        "query": "python",
        "results": [],
        "total_count": 0,
        "page": 1,
        "page_size": 10,
        "message": None,
    }

    with patch("src.api.search.get_search_service") as mock_svc:
        service = MagicMock()
        service.search = AsyncMock(return_value=mock_result)
        mock_svc.return_value = service

        response = await client.get(
            "/search", params={"q": "python", "content_type": "quiz"}
        )

    assert response.status_code == 200
