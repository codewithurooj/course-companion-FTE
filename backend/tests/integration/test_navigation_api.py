"""
Integration tests for navigation API endpoints.
Uses mocked NavigationService to test HTTP layer.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4, UUID
from datetime import datetime, timezone

from httpx import ASGITransport, AsyncClient

from src.schemas.navigation import ChapterMetadata


# --- Fixtures ---


@pytest.fixture
def mock_nav_service():
    """Provide a mocked NavigationService."""
    service = AsyncMock()
    return service


@pytest.fixture
async def nav_client(mock_nav_service):
    """Async HTTP client with mocked navigation service."""
    with patch("src.api.navigation.get_navigation_service", return_value=mock_nav_service), \
         patch("src.database.check_db_health", new_callable=AsyncMock) as mock_db, \
         patch("src.storage.check_storage_health") as mock_storage:
        mock_db.return_value = {"status": "healthy", "latency_ms": 1.0}
        mock_storage.return_value = {"status": "healthy", "latency_ms": 50.0}

        from src.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test", headers={"Authorization": "Bearer test-chatgpt-api-key"}) as ac:
            yield ac, mock_nav_service


# --- US1: GET /chapters/{id}/next ---


class TestGetNextChapterAPI:
    """Integration tests for GET /chapters/{chapter_id}/next."""

    @pytest.mark.asyncio
    async def test_returns_200_with_next_chapter(self, nav_client):
        """GET /chapters/{id}/next returns 200 with next chapter metadata."""
        client, mock_service = nav_client
        chapter_id = uuid4()
        next_id = uuid4()

        mock_service.get_next_chapter.return_value = ChapterMetadata(
            id=next_id, title="Chapter 2", order=2, is_locked=False
        )

        response = await client.get(f"/chapters/{chapter_id}/next")

        assert response.status_code == 200
        data = response.json()
        assert data["chapter"]["title"] == "Chapter 2"
        assert data["chapter"]["order"] == 2
        assert data["chapter"]["is_locked"] is False
        assert data["message"] is None

    @pytest.mark.asyncio
    async def test_returns_200_null_chapter_at_end(self, nav_client):
        """GET /chapters/{id}/next returns null chapter at last chapter."""
        client, mock_service = nav_client
        chapter_id = uuid4()

        mock_service.get_next_chapter.return_value = None

        response = await client.get(f"/chapters/{chapter_id}/next")

        assert response.status_code == 200
        data = response.json()
        assert data["chapter"] is None
        assert data["message"] == "No next chapter"

    @pytest.mark.asyncio
    async def test_returns_404_for_invalid_uuid(self, nav_client):
        """GET /chapters/{id}/next returns 404 for invalid chapter."""
        client, mock_service = nav_client
        from src.services.navigation_service import ChapterNotFoundError

        bad_id = uuid4()
        mock_service.get_next_chapter.side_effect = ChapterNotFoundError(bad_id)

        response = await client.get(f"/chapters/{bad_id}/next")

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_passes_user_tier_header(self, nav_client):
        """GET /chapters/{id}/next passes X-User-Tier to service."""
        client, mock_service = nav_client
        chapter_id = uuid4()

        mock_service.get_next_chapter.return_value = ChapterMetadata(
            id=uuid4(), title="Ch2", order=2, is_locked=False
        )

        response = await client.get(
            f"/chapters/{chapter_id}/next",
            headers={"X-User-Tier": "premium"},
        )

        assert response.status_code == 200
        mock_service.get_next_chapter.assert_called_once()
        call_args = mock_service.get_next_chapter.call_args
        assert call_args[0][1] == chapter_id  # chapter_id
        assert call_args[0][2] == "premium"  # user_tier


# --- US2: GET /chapters/{id}/previous ---


class TestGetPreviousChapterAPI:
    """Integration tests for GET /chapters/{chapter_id}/previous."""

    @pytest.mark.asyncio
    async def test_returns_200_with_previous_chapter(self, nav_client):
        """GET /chapters/{id}/previous returns 200 with previous chapter."""
        client, mock_service = nav_client
        chapter_id = uuid4()
        prev_id = uuid4()

        mock_service.get_previous_chapter.return_value = ChapterMetadata(
            id=prev_id, title="Chapter 1", order=1, is_locked=False
        )

        response = await client.get(f"/chapters/{chapter_id}/previous")

        assert response.status_code == 200
        data = response.json()
        assert data["chapter"]["title"] == "Chapter 1"
        assert data["chapter"]["order"] == 1

    @pytest.mark.asyncio
    async def test_returns_200_null_chapter_at_start(self, nav_client):
        """GET /chapters/{id}/previous returns null at first chapter."""
        client, mock_service = nav_client
        chapter_id = uuid4()

        mock_service.get_previous_chapter.return_value = None

        response = await client.get(f"/chapters/{chapter_id}/previous")

        assert response.status_code == 200
        data = response.json()
        assert data["chapter"] is None
        assert data["message"] == "No previous chapter"

    @pytest.mark.asyncio
    async def test_returns_404_for_invalid_uuid(self, nav_client):
        """GET /chapters/{id}/previous returns 404 for invalid chapter."""
        client, mock_service = nav_client
        from src.services.navigation_service import ChapterNotFoundError

        bad_id = uuid4()
        mock_service.get_previous_chapter.side_effect = ChapterNotFoundError(
            bad_id
        )

        response = await client.get(f"/chapters/{bad_id}/previous")

        assert response.status_code == 404


# --- US3: GET /courses/{id}/toc ---


class TestGetTOCAPI:
    """Integration tests for GET /courses/{course_id}/toc."""

    @pytest.mark.asyncio
    async def test_returns_200_with_full_chapter_list(self, nav_client):
        """GET /courses/{id}/toc returns 200 with all chapters."""
        client, mock_service = nav_client
        course_id = uuid4()

        mock_service.get_toc.return_value = {
            "course_id": course_id,
            "course_title": "Python 101",
            "chapters": [
                {
                    "id": uuid4(),
                    "title": "Intro",
                    "order": 1,
                    "is_locked": False,
                    "is_completed": None,
                },
                {
                    "id": uuid4(),
                    "title": "Basics",
                    "order": 2,
                    "is_locked": True,
                    "is_completed": None,
                },
            ],
            "total_chapters": 2,
            "completed_count": None,
        }

        response = await client.get(f"/courses/{course_id}/toc")

        assert response.status_code == 200
        data = response.json()
        assert data["course_title"] == "Python 101"
        assert len(data["chapters"]) == 2
        assert data["total_chapters"] == 2
        # is_completed should be omitted for unauthenticated
        assert "is_completed" not in data["chapters"][0]

    @pytest.mark.asyncio
    async def test_shows_is_locked_correctly(self, nav_client):
        """GET /courses/{id}/toc shows correct lock status."""
        client, mock_service = nav_client
        course_id = uuid4()

        mock_service.get_toc.return_value = {
            "course_id": course_id,
            "course_title": "Test",
            "chapters": [
                {
                    "id": uuid4(),
                    "title": "Free",
                    "order": 1,
                    "is_locked": False,
                    "is_completed": None,
                },
                {
                    "id": uuid4(),
                    "title": "Premium",
                    "order": 2,
                    "is_locked": True,
                    "is_completed": None,
                },
            ],
            "total_chapters": 2,
            "completed_count": None,
        }

        response = await client.get(f"/courses/{course_id}/toc")

        assert response.status_code == 200
        data = response.json()
        assert data["chapters"][0]["is_locked"] is False
        assert data["chapters"][1]["is_locked"] is True

    @pytest.mark.asyncio
    async def test_returns_404_for_invalid_course(self, nav_client):
        """GET /courses/{id}/toc returns 404 for invalid course."""
        client, mock_service = nav_client
        from src.services.navigation_service import CourseNotFoundError

        bad_id = uuid4()
        mock_service.get_toc.side_effect = CourseNotFoundError(bad_id)

        response = await client.get(f"/courses/{bad_id}/toc")

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_authenticated_includes_completion(self, nav_client):
        """GET /courses/{id}/toc with X-User-Id includes is_completed."""
        client, mock_service = nav_client
        course_id = uuid4()
        user_id = uuid4()

        mock_service.get_toc.return_value = {
            "course_id": course_id,
            "course_title": "Test",
            "chapters": [
                {
                    "id": uuid4(),
                    "title": "Ch1",
                    "order": 1,
                    "is_locked": False,
                    "is_completed": False,
                },
            ],
            "total_chapters": 1,
            "completed_count": 0,
        }

        response = await client.get(
            f"/courses/{course_id}/toc",
            headers={"X-User-Id": str(user_id)},
        )

        assert response.status_code == 200
        data = response.json()
        assert "is_completed" in data["chapters"][0]
        assert data["completed_count"] == 0


# --- US4: GET /users/{id}/current-chapter ---


class TestGetCurrentChapterAPI:
    """Integration tests for GET /users/{user_id}/current-chapter."""

    @pytest.mark.asyncio
    async def test_returns_200_with_current_position(self, nav_client):
        """GET /users/{id}/current-chapter returns 200 with position."""
        client, mock_service = nav_client
        user_id = uuid4()
        chapter_id = uuid4()
        course_id = uuid4()
        now = datetime.now(timezone.utc)

        mock_service.get_current_chapter.return_value = {
            "course_id": course_id,
            "course_title": "Python 101",
            "current_chapter": ChapterMetadata(
                id=chapter_id, title="Chapter 7", order=7, is_locked=False
            ),
            "last_accessed": now,
        }

        response = await client.get(f"/users/{user_id}/current-chapter")

        assert response.status_code == 200
        data = response.json()
        assert data["course_title"] == "Python 101"
        assert data["current_chapter"]["title"] == "Chapter 7"
        assert data["current_chapter"]["order"] == 7
        assert "last_accessed" in data

    @pytest.mark.asyncio
    async def test_handles_new_user_fallback(self, nav_client):
        """GET /users/{id}/current-chapter with course_id returns first chapter for new user."""
        client, mock_service = nav_client
        user_id = uuid4()
        course_id = uuid4()
        chapter_id = uuid4()
        now = datetime.now(timezone.utc)

        mock_service.get_current_chapter.return_value = {
            "course_id": course_id,
            "course_title": "Intro Course",
            "current_chapter": ChapterMetadata(
                id=chapter_id, title="Chapter 1", order=1, is_locked=False
            ),
            "last_accessed": now,
        }

        response = await client.get(
            f"/users/{user_id}/current-chapter",
            params={"course_id": str(course_id)},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["current_chapter"]["order"] == 1

    @pytest.mark.asyncio
    async def test_returns_404_for_invalid_user(self, nav_client):
        """GET /users/{id}/current-chapter returns 404 for invalid user."""
        client, mock_service = nav_client
        from src.services.navigation_service import UserNotFoundError

        bad_id = uuid4()
        mock_service.get_current_chapter.side_effect = UserNotFoundError(bad_id)

        response = await client.get(f"/users/{bad_id}/current-chapter")

        assert response.status_code == 404
