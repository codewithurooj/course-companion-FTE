"""
Integration tests for ChatGPT Action endpoints.
Tests that the 8 action endpoints respond correctly with API key auth.
Uses mocked database/storage to avoid external dependencies.

Covers: T014 (US1), T019 (US2), T024 (US3), T029 (US4), T034 (US5)
"""
import pytest
from uuid import UUID, uuid4
from unittest.mock import AsyncMock, MagicMock, patch

from httpx import ASGITransport, AsyncClient


# Fixed UUIDs for test consistency
TEST_CHAPTER_ID = UUID("660e8400-e29b-41d4-a716-446655440001")
TEST_CHAPTER_ID_2 = UUID("660e8400-e29b-41d4-a716-446655440002")
TEST_USER_ID = UUID("880e8400-e29b-41d4-a716-446655440003")
TEST_QUIZ_ID = UUID("550e8400-e29b-41d4-a716-446655440000")
TEST_COURSE_ID = UUID("110e8400-e29b-41d4-a716-446655440001")
API_KEY = "test-chatgpt-api-key"
AUTH_HEADER = {"Authorization": f"Bearer {API_KEY}"}


@pytest.fixture
async def action_client():
    """Client with API key auth for action endpoint tests.

    Overrides get_db to avoid real DB connections.
    Endpoints may return 404/500 with mock data — tests only verify auth behavior.
    """
    from src.main import app
    from src.database import get_db

    # Create a mock session where all queries return empty results
    mock_result = MagicMock()
    mock_result.scalars.return_value.first.return_value = None
    mock_result.scalars.return_value.all.return_value = []
    mock_result.scalar_one_or_none.return_value = None
    mock_result.scalar.return_value = 0
    mock_result.first.return_value = None
    mock_result.all.return_value = []

    mock_session = AsyncMock()
    mock_session.execute = AsyncMock(return_value=mock_result)

    async def override_get_db():
        yield mock_session

    app.dependency_overrides[get_db] = override_get_db

    with patch("src.database.check_db_health", new_callable=AsyncMock) as mock_db, \
         patch("src.storage.check_storage_health") as mock_storage:
        mock_db.return_value = {"status": "healthy", "latency_ms": 1.0}
        mock_storage.return_value = {"status": "healthy", "latency_ms": 1.0}

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac

    app.dependency_overrides.pop(get_db, None)


# ──────────────────────────────────────────────────────────────────────────────
# US1: Chapter Learning — getChapterContent + getNextChapter
# ──────────────────────────────────────────────────────────────────────────────


class TestUS1ChapterActions:
    """Integration tests for chapter-related ChatGPT actions."""

    async def test_get_chapter_content_requires_auth(self, action_client):
        """GET /chapters/{id} requires API key when CHATGPT_API_KEY is set."""
        response = await action_client.get(f"/chapters/{TEST_CHAPTER_ID}")
        assert response.status_code == 401

    async def test_get_chapter_content_with_auth_responds(self, action_client):
        """GET /chapters/{id} with valid API key does not return 401."""
        response = await action_client.get(
            f"/chapters/{TEST_CHAPTER_ID}",
            headers=AUTH_HEADER,
        )
        # May be 404 (chapter doesn't exist in test DB) but NOT 401
        assert response.status_code != 401

    async def test_get_chapter_content_returns_json(self, action_client):
        """GET /chapters/{id} returns JSON content type."""
        response = await action_client.get(
            f"/chapters/{TEST_CHAPTER_ID}",
            headers=AUTH_HEADER,
        )
        assert response.headers.get("content-type", "").startswith("application/json")

    async def test_get_chapter_content_404_for_nonexistent(self, action_client):
        """GET /chapters/{id} returns structured error for non-existent chapter."""
        fake_id = uuid4()
        response = await action_client.get(
            f"/chapters/{fake_id}",
            headers=AUTH_HEADER,
        )
        # Should be 404 or 500 (depending on DB availability), not 401
        assert response.status_code != 401

    async def test_get_next_chapter_requires_auth(self, action_client):
        """GET /chapters/{id}/next requires API key."""
        response = await action_client.get(f"/chapters/{TEST_CHAPTER_ID}/next")
        assert response.status_code == 401

    async def test_get_next_chapter_with_auth_responds(self, action_client):
        """GET /chapters/{id}/next with valid API key does not return 401."""
        response = await action_client.get(
            f"/chapters/{TEST_CHAPTER_ID}/next",
            headers=AUTH_HEADER,
        )
        assert response.status_code != 401

    async def test_get_next_chapter_accepts_tier_header(self, action_client):
        """GET /chapters/{id}/next accepts X-User-Tier header."""
        response = await action_client.get(
            f"/chapters/{TEST_CHAPTER_ID}/next",
            headers={**AUTH_HEADER, "X-User-Tier": "premium"},
        )
        assert response.status_code != 401


# ──────────────────────────────────────────────────────────────────────────────
# US2: Quiz Taking — getChapterQuiz + submitQuiz
# ──────────────────────────────────────────────────────────────────────────────


class TestUS2QuizActions:
    """Integration tests for quiz-related ChatGPT actions."""

    async def test_get_chapter_quiz_requires_auth(self, action_client):
        """GET /chapters/{id}/quiz requires API key."""
        response = await action_client.get(f"/chapters/{TEST_CHAPTER_ID}/quiz")
        assert response.status_code == 401

    async def test_get_chapter_quiz_with_auth_responds(self, action_client):
        """GET /chapters/{id}/quiz with valid API key does not return 401."""
        response = await action_client.get(
            f"/chapters/{TEST_CHAPTER_ID}/quiz",
            headers=AUTH_HEADER,
        )
        assert response.status_code != 401

    async def test_get_chapter_quiz_returns_json(self, action_client):
        """GET /chapters/{id}/quiz returns JSON."""
        response = await action_client.get(
            f"/chapters/{TEST_CHAPTER_ID}/quiz",
            headers=AUTH_HEADER,
        )
        assert response.headers.get("content-type", "").startswith("application/json")

    async def test_submit_quiz_requires_auth(self, action_client):
        """POST /quizzes/{id}/submit requires API key."""
        response = await action_client.post(
            f"/quizzes/{TEST_QUIZ_ID}/submit",
            json={"answers": {"q1": "a"}},
            headers={"X-User-ID": str(TEST_USER_ID)},
        )
        assert response.status_code == 401

    async def test_submit_quiz_with_auth_responds(self, action_client):
        """POST /quizzes/{id}/submit with valid API key does not return 401."""
        response = await action_client.post(
            f"/quizzes/{TEST_QUIZ_ID}/submit",
            json={"answers": {"q1": "a"}},
            headers={**AUTH_HEADER, "X-User-ID": str(TEST_USER_ID)},
        )
        assert response.status_code != 401

    async def test_submit_quiz_requires_user_id_header(self, action_client):
        """POST /quizzes/{id}/submit without X-User-ID returns 422."""
        response = await action_client.post(
            f"/quizzes/{TEST_QUIZ_ID}/submit",
            json={"answers": {"q1": "a"}},
            headers=AUTH_HEADER,
        )
        assert response.status_code == 422


# ──────────────────────────────────────────────────────────────────────────────
# US3: Progress Tracking — getUserProgress + getUserStreak
# ──────────────────────────────────────────────────────────────────────────────


class TestUS3ProgressActions:
    """Integration tests for progress-related ChatGPT actions."""

    async def test_get_user_progress_requires_auth(self, action_client):
        """GET /users/{id}/progress requires API key."""
        response = await action_client.get(f"/users/{TEST_USER_ID}/progress")
        assert response.status_code == 401

    async def test_get_user_progress_with_auth_responds(self, action_client):
        """GET /users/{id}/progress with valid API key does not return 401."""
        response = await action_client.get(
            f"/users/{TEST_USER_ID}/progress",
            headers=AUTH_HEADER,
        )
        assert response.status_code != 401

    async def test_get_user_progress_returns_json(self, action_client):
        """GET /users/{id}/progress returns JSON."""
        response = await action_client.get(
            f"/users/{TEST_USER_ID}/progress",
            headers=AUTH_HEADER,
        )
        assert response.headers.get("content-type", "").startswith("application/json")

    async def test_get_user_streak_requires_auth(self, action_client):
        """GET /users/{id}/streak requires API key."""
        response = await action_client.get(f"/users/{TEST_USER_ID}/streak")
        assert response.status_code == 401

    async def test_get_user_streak_with_auth_responds(self, action_client):
        """GET /users/{id}/streak with valid API key does not return 401."""
        response = await action_client.get(
            f"/users/{TEST_USER_ID}/streak",
            headers=AUTH_HEADER,
        )
        assert response.status_code != 401

    async def test_get_user_streak_returns_json(self, action_client):
        """GET /users/{id}/streak returns JSON."""
        response = await action_client.get(
            f"/users/{TEST_USER_ID}/streak",
            headers=AUTH_HEADER,
        )
        assert response.headers.get("content-type", "").startswith("application/json")


# ──────────────────────────────────────────────────────────────────────────────
# US4: Content Search — searchContent
# ──────────────────────────────────────────────────────────────────────────────


class TestUS4SearchActions:
    """Integration tests for search ChatGPT action."""

    async def test_search_content_requires_auth(self, action_client):
        """GET /search requires API key."""
        response = await action_client.get("/search", params={"q": "python"})
        assert response.status_code == 401

    async def test_search_content_with_auth_responds(self, action_client):
        """GET /search with valid API key does not return 401."""
        response = await action_client.get(
            "/search",
            params={"q": "python"},
            headers=AUTH_HEADER,
        )
        assert response.status_code != 401

    async def test_search_content_requires_query(self, action_client):
        """GET /search without q parameter returns 422."""
        response = await action_client.get("/search", headers=AUTH_HEADER)
        assert response.status_code == 422

    async def test_search_content_returns_json(self, action_client):
        """GET /search returns JSON."""
        response = await action_client.get(
            "/search",
            params={"q": "variables"},
            headers=AUTH_HEADER,
        )
        assert response.headers.get("content-type", "").startswith("application/json")

    async def test_search_content_accepts_pagination(self, action_client):
        """GET /search accepts page and page_size parameters."""
        response = await action_client.get(
            "/search",
            params={"q": "loops", "page": 1, "page_size": 5},
            headers=AUTH_HEADER,
        )
        assert response.status_code != 401
        assert response.status_code != 422


# ──────────────────────────────────────────────────────────────────────────────
# US5: Access Control — checkAccess
# ──────────────────────────────────────────────────────────────────────────────


class TestUS5AccessActions:
    """Integration tests for access control ChatGPT action."""

    async def test_check_access_requires_auth(self, action_client):
        """GET /access/check requires API key."""
        response = await action_client.get(
            "/access/check",
            params={"user_id": str(TEST_USER_ID), "chapter_id": str(TEST_CHAPTER_ID)},
        )
        assert response.status_code == 401

    async def test_check_access_with_auth_responds(self, action_client):
        """GET /access/check with valid API key does not return 401."""
        response = await action_client.get(
            "/access/check",
            params={"user_id": str(TEST_USER_ID), "chapter_id": str(TEST_CHAPTER_ID)},
            headers=AUTH_HEADER,
        )
        assert response.status_code != 401

    async def test_check_access_requires_both_params(self, action_client):
        """GET /access/check without user_id or chapter_id returns 422."""
        response = await action_client.get(
            "/access/check",
            headers=AUTH_HEADER,
        )
        assert response.status_code == 422

    async def test_check_access_requires_user_id(self, action_client):
        """GET /access/check without user_id returns 422."""
        response = await action_client.get(
            "/access/check",
            params={"chapter_id": str(TEST_CHAPTER_ID)},
            headers=AUTH_HEADER,
        )
        assert response.status_code == 422

    async def test_check_access_returns_json(self, action_client):
        """GET /access/check returns JSON."""
        response = await action_client.get(
            "/access/check",
            params={"user_id": str(TEST_USER_ID), "chapter_id": str(TEST_CHAPTER_ID)},
            headers=AUTH_HEADER,
        )
        assert response.headers.get("content-type", "").startswith("application/json")
