"""
Integration tests for Courses API.
TDD: Tests for GET /courses (US1) and GET /courses/{id} (US2).
"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from uuid import uuid4
from datetime import datetime, timezone


@pytest.fixture
def mock_course_service():
    """Fixture to mock CourseService."""
    with patch("src.api.courses.get_course_service") as mock:
        service = MagicMock()
        mock.return_value = service
        yield service


class TestGetCoursesEndpoint:
    """Integration tests for GET /courses endpoint (US1)."""

    @pytest.mark.asyncio
    async def test_get_courses_returns_200_with_list(self, client, mock_course_service):
        """GET /courses returns 200 with list of courses and pagination."""
        mock_course_service.list_courses = AsyncMock(return_value={
            "courses": [],
            "pagination": {"offset": 0, "limit": 20, "total": 0, "has_more": False},
        })

        response = await client.get("/courses")
        assert response.status_code == 200
        data = response.json()
        assert "courses" in data
        assert "pagination" in data
        assert isinstance(data["courses"], list)

    @pytest.mark.asyncio
    async def test_get_courses_empty_list_returns_200(self, client, mock_course_service):
        """GET /courses returns 200 with empty list when no courses exist."""
        mock_course_service.list_courses = AsyncMock(return_value={
            "courses": [],
            "pagination": {"offset": 0, "limit": 20, "total": 0, "has_more": False},
        })

        response = await client.get("/courses")
        assert response.status_code == 200
        data = response.json()
        assert data["courses"] == []
        assert data["pagination"]["total"] == 0

    @pytest.mark.asyncio
    async def test_get_courses_pagination_defaults(self, client, mock_course_service):
        """GET /courses uses default pagination (offset=0, limit=20)."""
        mock_course_service.list_courses = AsyncMock(return_value={
            "courses": [],
            "pagination": {"offset": 0, "limit": 20, "total": 0, "has_more": False},
        })

        response = await client.get("/courses")
        assert response.status_code == 200
        data = response.json()
        pagination = data["pagination"]
        assert pagination["offset"] == 0
        assert pagination["limit"] == 20

    @pytest.mark.asyncio
    async def test_get_courses_with_custom_offset_limit(self, client, mock_course_service):
        """GET /courses respects offset and limit query params."""
        mock_course_service.list_courses = AsyncMock(return_value={
            "courses": [],
            "pagination": {"offset": 10, "limit": 5, "total": 0, "has_more": False},
        })

        response = await client.get("/courses?offset=10&limit=5")
        assert response.status_code == 200
        data = response.json()
        pagination = data["pagination"]
        assert pagination["offset"] == 10
        assert pagination["limit"] == 5

    @pytest.mark.asyncio
    async def test_get_courses_includes_required_fields(self, client, mock_course_service):
        """Each course in response has required fields per contract."""
        course_id = uuid4()
        mock_course_service.list_courses = AsyncMock(return_value={
            "courses": [{
                "id": course_id,
                "title": "Python Basics",
                "description": "Learn Python",
                "slug": "python-basics",
                "thumbnail_url": "https://example.com/thumb.jpg",
                "chapter_count": 10,
                "total_duration_minutes": 120,
                "free_chapter_count": 3,
            }],
            "pagination": {"offset": 0, "limit": 20, "total": 1, "has_more": False},
        })

        response = await client.get("/courses")
        assert response.status_code == 200
        data = response.json()
        assert len(data["courses"]) == 1
        course = data["courses"][0]
        assert course["id"] == str(course_id)
        assert course["title"] == "Python Basics"
        assert course["slug"] == "python-basics"
        assert course["chapter_count"] == 10
        assert course["total_duration_minutes"] == 120
        assert course["free_chapter_count"] == 3

    @pytest.mark.asyncio
    async def test_get_courses_has_more_pagination(self, client, mock_course_service):
        """Pagination has_more correctly indicates more results."""
        mock_course_service.list_courses = AsyncMock(return_value={
            "courses": [],
            "pagination": {"offset": 0, "limit": 20, "total": 50, "has_more": True},
        })

        response = await client.get("/courses")
        assert response.status_code == 200
        data = response.json()
        assert data["pagination"]["has_more"] is True

    @pytest.mark.asyncio
    async def test_get_courses_validates_offset_minimum(self, client, mock_course_service):
        """GET /courses rejects negative offset."""
        response = await client.get("/courses?offset=-1")
        assert response.status_code == 422  # Validation error

    @pytest.mark.asyncio
    async def test_get_courses_validates_limit_minimum(self, client, mock_course_service):
        """GET /courses rejects limit less than 1."""
        response = await client.get("/courses?limit=0")
        assert response.status_code == 422  # Validation error

    @pytest.mark.asyncio
    async def test_get_courses_validates_limit_maximum(self, client, mock_course_service):
        """GET /courses rejects limit greater than 100."""
        response = await client.get("/courses?limit=101")
        assert response.status_code == 422  # Validation error


class TestGetCourseByIdEndpoint:
    """Integration tests for GET /courses/{course_id} endpoint (US2)."""

    @pytest.mark.asyncio
    async def test_get_course_returns_200_with_details(self, client, mock_course_service):
        """GET /courses/{id} returns 200 with complete course details."""
        course_id = uuid4()
        mock_course_service.get_course_by_id = AsyncMock(return_value={
            "id": course_id,
            "title": "Python Basics",
            "description": "Learn Python from scratch",
            "slug": "python-basics",
            "thumbnail_url": "https://example.com/thumb.jpg",
            "chapter_count": 3,
            "total_duration_minutes": 45,
            "free_chapter_count": 1,
            "is_published": True,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
            "chapters": [
                {"id": uuid4(), "title": "Ch 1", "order": 1, "estimated_minutes": 15, "is_premium": False},
                {"id": uuid4(), "title": "Ch 2", "order": 2, "estimated_minutes": 15, "is_premium": True},
                {"id": uuid4(), "title": "Ch 3", "order": 3, "estimated_minutes": 15, "is_premium": True},
            ],
        })

        response = await client.get(f"/courses/{course_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(course_id)
        assert data["title"] == "Python Basics"
        assert data["is_published"] is True
        assert len(data["chapters"]) == 3

    @pytest.mark.asyncio
    async def test_get_course_returns_404_for_invalid_id(self, client, mock_course_service):
        """GET /courses/{id} returns 404 for non-existent course."""
        from src.services.course_service import CourseNotFoundError

        course_id = uuid4()
        mock_course_service.get_course_by_id = AsyncMock(
            side_effect=CourseNotFoundError(course_id)
        )

        response = await client.get(f"/courses/{course_id}")
        assert response.status_code == 404
        data = response.json()
        # Check error field exists (case-insensitive match)
        assert "error" in data
        assert data["error"].lower() == "not_found"

    @pytest.mark.asyncio
    async def test_get_course_shows_chapter_premium_status(self, client, mock_course_service):
        """GET /courses/{id} shows which chapters are free vs premium."""
        course_id = uuid4()
        mock_course_service.get_course_by_id = AsyncMock(return_value={
            "id": course_id,
            "title": "Test Course",
            "description": None,
            "slug": "test-course",
            "thumbnail_url": None,
            "chapter_count": 2,
            "total_duration_minutes": 30,
            "free_chapter_count": 1,
            "is_published": True,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
            "chapters": [
                {"id": uuid4(), "title": "Free Chapter", "order": 1, "estimated_minutes": 15, "is_premium": False},
                {"id": uuid4(), "title": "Premium Chapter", "order": 2, "estimated_minutes": 15, "is_premium": True},
            ],
        })

        response = await client.get(f"/courses/{course_id}")
        assert response.status_code == 200
        data = response.json()
        chapters = data["chapters"]
        assert chapters[0]["is_premium"] is False
        assert chapters[1]["is_premium"] is True

    @pytest.mark.asyncio
    async def test_get_course_chapters_ordered(self, client, mock_course_service):
        """GET /courses/{id} returns chapters in correct order."""
        course_id = uuid4()
        mock_course_service.get_course_by_id = AsyncMock(return_value={
            "id": course_id,
            "title": "Test Course",
            "description": None,
            "slug": "test-course",
            "thumbnail_url": None,
            "chapter_count": 3,
            "total_duration_minutes": 45,
            "free_chapter_count": 3,
            "is_published": True,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
            "chapters": [
                {"id": uuid4(), "title": "Chapter 1", "order": 1, "estimated_minutes": 15, "is_premium": False},
                {"id": uuid4(), "title": "Chapter 2", "order": 2, "estimated_minutes": 15, "is_premium": False},
                {"id": uuid4(), "title": "Chapter 3", "order": 3, "estimated_minutes": 15, "is_premium": False},
            ],
        })

        response = await client.get(f"/courses/{course_id}")
        assert response.status_code == 200
        data = response.json()
        orders = [ch["order"] for ch in data["chapters"]]
        assert orders == [1, 2, 3]

    @pytest.mark.asyncio
    async def test_get_course_includes_timestamps(self, client, mock_course_service):
        """GET /courses/{id} includes created_at and updated_at."""
        course_id = uuid4()
        now = datetime.now(timezone.utc)
        mock_course_service.get_course_by_id = AsyncMock(return_value={
            "id": course_id,
            "title": "Test",
            "description": None,
            "slug": "test",
            "thumbnail_url": None,
            "chapter_count": 0,
            "total_duration_minutes": 0,
            "free_chapter_count": 0,
            "is_published": True,
            "created_at": now,
            "updated_at": now,
            "chapters": [],
        })

        response = await client.get(f"/courses/{course_id}")
        assert response.status_code == 200
        data = response.json()
        assert "created_at" in data
        assert "updated_at" in data
