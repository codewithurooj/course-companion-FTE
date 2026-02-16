"""
Integration tests for Chapters API.
TDD: Tests for GET /chapters/{id} (US3) and GET /courses/{id}/chapters (US4).
"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from uuid import uuid4
from datetime import datetime, timezone


@pytest.fixture
def mock_chapter_service():
    """Fixture to mock ChapterService."""
    with patch("src.api.chapters.get_chapter_service") as mock:
        service = MagicMock()
        mock.return_value = service
        yield service


@pytest.fixture
def mock_content_service():
    """Fixture to mock ContentService."""
    with patch("src.api.chapters.get_content_service") as mock:
        service = MagicMock()
        mock.return_value = service
        yield service


@pytest.fixture
def mock_access_service():
    """Fixture to mock AccessService."""
    with patch("src.api.chapters.get_access_service") as mock:
        service = MagicMock()
        mock.return_value = service
        yield service


class TestGetChapterContentEndpoint:
    """Integration tests for GET /chapters/{chapter_id} endpoint (US3)."""

    @pytest.mark.asyncio
    async def test_get_chapter_returns_200_with_content(
        self, client, mock_chapter_service, mock_content_service, mock_access_service
    ):
        """GET /chapters/{id} returns 200 with full chapter content."""
        chapter_id = uuid4()
        mock_chapter = MagicMock(
            id=chapter_id,
            title="Introduction",
            content_path="courses/python/chapters/1.md",
            order=1,
            estimated_minutes=15,
            is_premium=False,
            current_version=1,
        )
        mock_chapter_service.get_chapter_by_id = AsyncMock(return_value=mock_chapter)
        mock_access_service.check_chapter_access = MagicMock(return_value=True)
        mock_content_service.get_content = MagicMock(
            return_value=b"# Introduction\n\nWelcome to Python!"
        )

        response = await client.get(f"/chapters/{chapter_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(chapter_id)
        assert data["title"] == "Introduction"
        assert "# Introduction" in data["content"]
        assert data["version"] == 1

    @pytest.mark.asyncio
    async def test_get_chapter_returns_404_for_invalid_id(
        self, client, mock_chapter_service, mock_content_service, mock_access_service
    ):
        """GET /chapters/{id} returns 404 for non-existent chapter."""
        from src.services.chapter_service import ChapterNotFoundError

        chapter_id = uuid4()
        mock_chapter_service.get_chapter_by_id = AsyncMock(
            side_effect=ChapterNotFoundError(chapter_id)
        )

        response = await client.get(f"/chapters/{chapter_id}")
        assert response.status_code == 404
        data = response.json()
        assert data["error"].lower() == "not_found"

    @pytest.mark.asyncio
    async def test_get_chapter_returns_403_for_premium_free_user(
        self, client, mock_chapter_service, mock_content_service, mock_access_service
    ):
        """GET /chapters/{id} returns 403 for premium chapter with free user."""
        from src.services.access_service import AccessDeniedError

        chapter_id = uuid4()
        mock_chapter = MagicMock(
            id=chapter_id,
            title="Premium Chapter",
            is_premium=True,
        )
        mock_chapter_service.get_chapter_by_id = AsyncMock(return_value=mock_chapter)
        mock_access_service.check_chapter_access = MagicMock(
            side_effect=AccessDeniedError("Premium required", required_tier="premium")
        )

        response = await client.get(f"/chapters/{chapter_id}")
        assert response.status_code == 403
        data = response.json()
        # HTTPException wraps detail - check both structures
        error_code = data.get("error") or data.get("detail", {}).get("error", "")
        assert error_code.lower() == "premium_required"

    @pytest.mark.asyncio
    async def test_get_chapter_preserves_code_blocks(
        self, client, mock_chapter_service, mock_content_service, mock_access_service
    ):
        """GET /chapters/{id} preserves code snippets with language tags."""
        chapter_id = uuid4()
        content_with_code = """# Python Basics

```python
def hello():
    print("Hello, World!")
```

```javascript
console.log("Hello!");
```
"""
        mock_chapter = MagicMock(
            id=chapter_id,
            title="Python Basics",
            content_path="courses/python/chapters/1.md",
            order=1,
            estimated_minutes=15,
            is_premium=False,
            current_version=1,
        )
        mock_chapter_service.get_chapter_by_id = AsyncMock(return_value=mock_chapter)
        mock_access_service.check_chapter_access = MagicMock(return_value=True)
        mock_content_service.get_content = MagicMock(
            return_value=content_with_code.encode("utf-8")
        )

        response = await client.get(f"/chapters/{chapter_id}")
        assert response.status_code == 200
        data = response.json()
        assert "```python" in data["content"]
        assert "```javascript" in data["content"]
        assert 'print("Hello, World!")' in data["content"]

    @pytest.mark.asyncio
    async def test_get_chapter_returns_503_for_r2_unavailable(
        self, client, mock_chapter_service, mock_content_service, mock_access_service
    ):
        """GET /chapters/{id} returns 503 when R2 is unavailable."""
        from src.services.content_service import StorageUnavailableError

        chapter_id = uuid4()
        mock_chapter = MagicMock(
            id=chapter_id,
            title="Test",
            content_path="courses/test/chapters/1.md",
            is_premium=False,
        )
        mock_chapter_service.get_chapter_by_id = AsyncMock(return_value=mock_chapter)
        mock_access_service.check_chapter_access = MagicMock(return_value=True)
        mock_content_service.get_content = MagicMock(
            side_effect=StorageUnavailableError("R2 unavailable")
        )

        response = await client.get(f"/chapters/{chapter_id}")
        assert response.status_code == 503
        assert "Retry-After" in response.headers


class TestGetCourseChaptersEndpoint:
    """Integration tests for GET /courses/{course_id}/chapters endpoint (US4)."""

    @pytest.mark.asyncio
    async def test_get_course_chapters_returns_200_with_list(
        self, client, mock_chapter_service
    ):
        """GET /courses/{id}/chapters returns 200 with chapter list."""
        course_id = uuid4()
        mock_chapter_service.list_chapters_by_course = AsyncMock(return_value={
            "course_id": course_id,
            "course_title": "Python Basics",
            "chapters": [
                {"id": uuid4(), "title": "Ch 1", "order": 1, "estimated_minutes": 15, "is_premium": False, "current_version": 1},
                {"id": uuid4(), "title": "Ch 2", "order": 2, "estimated_minutes": 20, "is_premium": True, "current_version": 1},
            ],
        })

        response = await client.get(f"/courses/{course_id}/chapters")
        assert response.status_code == 200
        data = response.json()
        assert data["course_id"] == str(course_id)
        assert data["course_title"] == "Python Basics"
        assert len(data["chapters"]) == 2

    @pytest.mark.asyncio
    async def test_get_course_chapters_ordered_by_order(
        self, client, mock_chapter_service
    ):
        """GET /courses/{id}/chapters returns chapters ordered by order field."""
        course_id = uuid4()
        mock_chapter_service.list_chapters_by_course = AsyncMock(return_value={
            "course_id": course_id,
            "course_title": "Test Course",
            "chapters": [
                {"id": uuid4(), "title": "Ch 1", "order": 1, "estimated_minutes": 15, "is_premium": False, "current_version": 1},
                {"id": uuid4(), "title": "Ch 2", "order": 2, "estimated_minutes": 15, "is_premium": False, "current_version": 1},
                {"id": uuid4(), "title": "Ch 3", "order": 3, "estimated_minutes": 15, "is_premium": False, "current_version": 1},
            ],
        })

        response = await client.get(f"/courses/{course_id}/chapters")
        assert response.status_code == 200
        data = response.json()
        orders = [ch["order"] for ch in data["chapters"]]
        assert orders == [1, 2, 3]

    @pytest.mark.asyncio
    async def test_get_course_chapters_shows_premium_status(
        self, client, mock_chapter_service
    ):
        """GET /courses/{id}/chapters shows premium status on each chapter."""
        course_id = uuid4()
        mock_chapter_service.list_chapters_by_course = AsyncMock(return_value={
            "course_id": course_id,
            "course_title": "Test Course",
            "chapters": [
                {"id": uuid4(), "title": "Free", "order": 1, "estimated_minutes": 15, "is_premium": False, "current_version": 1},
                {"id": uuid4(), "title": "Premium", "order": 2, "estimated_minutes": 15, "is_premium": True, "current_version": 1},
            ],
        })

        response = await client.get(f"/courses/{course_id}/chapters")
        assert response.status_code == 200
        data = response.json()
        assert data["chapters"][0]["is_premium"] is False
        assert data["chapters"][1]["is_premium"] is True

    @pytest.mark.asyncio
    async def test_get_course_chapters_returns_404_for_invalid_course(
        self, client, mock_chapter_service
    ):
        """GET /courses/{id}/chapters returns 404 for non-existent course."""
        from src.services.course_service import CourseNotFoundError

        course_id = uuid4()
        mock_chapter_service.list_chapters_by_course = AsyncMock(
            side_effect=CourseNotFoundError(course_id)
        )

        response = await client.get(f"/courses/{course_id}/chapters")
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_get_course_chapters_includes_current_version(
        self, client, mock_chapter_service
    ):
        """GET /courses/{id}/chapters includes current_version on each chapter."""
        course_id = uuid4()
        mock_chapter_service.list_chapters_by_course = AsyncMock(return_value={
            "course_id": course_id,
            "course_title": "Test Course",
            "chapters": [
                {"id": uuid4(), "title": "Ch 1", "order": 1, "estimated_minutes": 15, "is_premium": False, "current_version": 3},
            ],
        })

        response = await client.get(f"/courses/{course_id}/chapters")
        assert response.status_code == 200
        data = response.json()
        assert data["chapters"][0]["current_version"] == 3


class TestChapterContentVersioning:
    """Integration tests for content versioning (US5)."""

    @pytest.mark.asyncio
    async def test_get_chapter_returns_latest_version_by_default(
        self, client, mock_chapter_service, mock_content_service, mock_access_service
    ):
        """GET /chapters/{id} without version returns latest (current_version)."""
        chapter_id = uuid4()
        mock_chapter = MagicMock(
            id=chapter_id,
            title="Test Chapter",
            content_path="courses/python/chapters/1_v3.md",
            order=1,
            estimated_minutes=15,
            is_premium=False,
            current_version=3,  # Latest version is 3
        )
        mock_chapter_service.get_chapter_by_id = AsyncMock(return_value=mock_chapter)
        mock_access_service.check_chapter_access = MagicMock(return_value=True)
        mock_content_service.get_content = MagicMock(return_value=b"# Version 3 content")

        response = await client.get(f"/chapters/{chapter_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["version"] == 3

    @pytest.mark.asyncio
    async def test_get_chapter_with_specific_version(
        self, client, mock_chapter_service, mock_content_service, mock_access_service
    ):
        """GET /chapters/{id}?version=1 returns specific version content."""
        chapter_id = uuid4()
        mock_chapter = MagicMock(
            id=chapter_id,
            title="Test Chapter",
            content_path="courses/python/chapters/1_v2.md",
            order=1,
            estimated_minutes=15,
            is_premium=False,
            current_version=2,
        )
        mock_version = MagicMock(
            content_path="courses/python/chapters/1_v1.md",
            version_number=1,
        )
        mock_chapter_service.get_chapter_by_id = AsyncMock(return_value=mock_chapter)
        mock_chapter_service.get_content_version = AsyncMock(return_value=mock_version)
        mock_access_service.check_chapter_access = MagicMock(return_value=True)
        mock_content_service.get_content = MagicMock(return_value=b"# Version 1 content")

        response = await client.get(f"/chapters/{chapter_id}?version=1")
        assert response.status_code == 200
        data = response.json()
        assert data["version"] == 1

    @pytest.mark.asyncio
    async def test_get_chapter_with_nonexistent_version_returns_404(
        self, client, mock_chapter_service, mock_content_service, mock_access_service
    ):
        """GET /chapters/{id}?version=999 returns 404 for non-existent version."""
        from src.services.chapter_service import VersionNotFoundError

        chapter_id = uuid4()
        mock_chapter = MagicMock(
            id=chapter_id,
            title="Test Chapter",
            is_premium=False,
            current_version=2,
        )
        mock_chapter_service.get_chapter_by_id = AsyncMock(return_value=mock_chapter)
        mock_chapter_service.get_content_version = AsyncMock(
            side_effect=VersionNotFoundError(chapter_id, 999)
        )
        mock_access_service.check_chapter_access = MagicMock(return_value=True)

        response = await client.get(f"/chapters/{chapter_id}?version=999")
        assert response.status_code == 404
        data = response.json()
        # The endpoint returns version_not_found error
        error_code = data.get("error", "")
        assert "not_found" in error_code.lower()  # version_not_found or not_found

    @pytest.mark.asyncio
    async def test_version_query_param_must_be_positive(
        self, client, mock_chapter_service, mock_content_service, mock_access_service
    ):
        """GET /chapters/{id}?version=0 is rejected (version must be >= 1)."""
        chapter_id = uuid4()
        response = await client.get(f"/chapters/{chapter_id}?version=0")
        assert response.status_code == 422  # Validation error
