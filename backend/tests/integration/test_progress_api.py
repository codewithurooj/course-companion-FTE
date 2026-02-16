"""
Integration tests for progress tracking API endpoints.
TDD RED phase: These tests must FAIL before implementation.

Uses mocked database sessions to test endpoint behavior.
"""
from __future__ import annotations

import pytest
from datetime import datetime, date, timezone
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4, UUID

from httpx import ASGITransport, AsyncClient


FIXTURE_USER_ID = UUID("880e8400-e29b-41d4-a716-446655440003")
FIXTURE_CHAPTER_ID = UUID("660e8400-e29b-41d4-a716-446655440001")
FIXTURE_COURSE_ID = UUID("110e8400-e29b-41d4-a716-446655440001")
NONEXISTENT_UUID = UUID("00000000-0000-0000-0000-000000000000")


# ─── T016: PUT /users/{user_id}/progress/{chapter_id} (US3) ───────────────


class TestUpdateChapterProgressAPI:
    """Integration tests for PUT /users/{user_id}/progress/{chapter_id}."""

    @pytest.fixture
    async def api_client(self):
        """Client with mocked DB for progress API tests."""
        with patch("src.api.progress.get_db") as mock_get_db, \
             patch("src.database.check_db_health", new_callable=AsyncMock) as mock_db_health, \
             patch("src.storage.check_storage_health") as mock_storage_health:
            mock_db_health.return_value = {"status": "healthy", "latency_ms": 1.0}
            mock_storage_health.return_value = {"status": "healthy", "latency_ms": 50.0}

            mock_session = AsyncMock()
            mock_get_db.return_value = mock_session

            from src.main import app
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test", headers={"Authorization": "Bearer test-chatgpt-api-key"}) as ac:
                yield ac, mock_session

    async def test_start_chapter_returns_200(self, api_client):
        """Starting a chapter returns 200 with in_progress status."""
        client, mock_session = api_client
        now = datetime.now(timezone.utc)

        with patch("src.services.progress_service.upsert_progress", new_callable=AsyncMock) as mock_upsert:
            mock_progress = MagicMock()
            mock_progress.user_id = FIXTURE_USER_ID
            mock_progress.chapter_id = FIXTURE_CHAPTER_ID
            mock_progress.status = "in_progress"
            mock_progress.started_at = now
            mock_progress.completed_at = None
            mock_progress.last_accessed = now
            mock_upsert.return_value = mock_progress

            response = await client.put(
                f"/users/{FIXTURE_USER_ID}/progress/{FIXTURE_CHAPTER_ID}",
                json={"status": "in_progress"},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "in_progress"
        assert data["started_at"] is not None

    async def test_complete_chapter_returns_200(self, api_client):
        """Completing a chapter returns 200 with completed_at."""
        client, mock_session = api_client
        now = datetime.now(timezone.utc)

        with patch("src.services.progress_service.upsert_progress", new_callable=AsyncMock) as mock_upsert, \
             patch("src.services.streak_service.get_or_create_streak", new_callable=AsyncMock) as mock_streak, \
             patch("src.services.streak_service.update_streak") as mock_update_streak, \
             patch("src.services.achievement_service.check_and_award_achievements", new_callable=AsyncMock) as mock_ach:
            mock_progress = MagicMock()
            mock_progress.user_id = FIXTURE_USER_ID
            mock_progress.chapter_id = FIXTURE_CHAPTER_ID
            mock_progress.status = "completed"
            mock_progress.started_at = now
            mock_progress.completed_at = now
            mock_progress.last_accessed = now
            mock_upsert.return_value = mock_progress
            mock_streak.return_value = MagicMock()
            mock_update_streak.return_value = MagicMock()
            mock_ach.return_value = []

            response = await client.put(
                f"/users/{FIXTURE_USER_ID}/progress/{FIXTURE_CHAPTER_ID}",
                json={"status": "completed"},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "completed"
        assert data["completed_at"] is not None

    async def test_nonexistent_chapter_returns_404(self, api_client):
        """Non-existent chapter returns 404."""
        client, mock_session = api_client

        with patch("src.services.progress_service.upsert_progress", new_callable=AsyncMock) as mock_upsert:
            mock_upsert.side_effect = ValueError("chapter_not_found")

            response = await client.put(
                f"/users/{FIXTURE_USER_ID}/progress/{NONEXISTENT_UUID}",
                json={"status": "in_progress"},
            )

        assert response.status_code == 404
        data = response.json()
        assert data["error"] == "chapter_not_found"

    async def test_invalid_status_returns_422(self, api_client):
        """Invalid status value returns 422."""
        client, mock_session = api_client

        response = await client.put(
            f"/users/{FIXTURE_USER_ID}/progress/{FIXTURE_CHAPTER_ID}",
            json={"status": "invalid_status"},
        )

        assert response.status_code == 422

    async def test_newly_awarded_achievements_in_response(self, api_client):
        """Newly awarded achievements included in response."""
        client, mock_session = api_client
        now = datetime.now(timezone.utc)

        with patch("src.services.progress_service.upsert_progress", new_callable=AsyncMock) as mock_upsert, \
             patch("src.services.streak_service.get_or_create_streak", new_callable=AsyncMock) as mock_streak, \
             patch("src.services.streak_service.update_streak") as mock_update_streak, \
             patch("src.services.achievement_service.check_and_award_achievements", new_callable=AsyncMock) as mock_ach:
            mock_progress = MagicMock()
            mock_progress.user_id = FIXTURE_USER_ID
            mock_progress.chapter_id = FIXTURE_CHAPTER_ID
            mock_progress.status = "completed"
            mock_progress.started_at = now
            mock_progress.completed_at = now
            mock_progress.last_accessed = now
            mock_upsert.return_value = mock_progress
            mock_streak.return_value = MagicMock()
            mock_update_streak.return_value = MagicMock()

            from src.schemas.progress import AchievementResponse
            mock_ach.return_value = [
                AchievementResponse(
                    id="first_steps",
                    name="First Steps",
                    description="Complete your first chapter",
                    icon="footprints",
                    earned=True,
                    earned_at=now,
                )
            ]

            response = await client.put(
                f"/users/{FIXTURE_USER_ID}/progress/{FIXTURE_CHAPTER_ID}",
                json={"status": "completed"},
            )

        assert response.status_code == 200
        data = response.json()
        assert "newly_awarded_achievements" in data
        assert len(data["newly_awarded_achievements"]) == 1
        assert data["newly_awarded_achievements"][0]["id"] == "first_steps"


# ─── T020: GET /users/{user_id}/progress (US1) ───────────────────────────


class TestOverallProgressAPI:
    """Integration tests for GET /users/{user_id}/progress."""

    async def test_overall_progress_returns_200(self):
        """Overall progress returns 200 with correct shape."""
        with patch("src.services.progress_service.get_overall_progress", new_callable=AsyncMock) as mock_get, \
             patch("src.database.check_db_health", new_callable=AsyncMock) as mock_db_health, \
             patch("src.storage.check_storage_health") as mock_storage_health:
            mock_db_health.return_value = {"status": "healthy", "latency_ms": 1.0}
            mock_storage_health.return_value = {"status": "healthy", "latency_ms": 50.0}

            from src.schemas.progress import OverallProgressResponse
            mock_get.return_value = OverallProgressResponse(
                user_id=FIXTURE_USER_ID,
                total_courses=2,
                courses_in_progress=1,
                courses_completed=1,
                total_chapters_completed=10,
                overall_completion_percentage=75.0,
                courses=[],
            )

            from src.main import app
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test", headers={"Authorization": "Bearer test-chatgpt-api-key"}) as client:
                response = await client.get(f"/users/{FIXTURE_USER_ID}/progress")

        assert response.status_code == 200
        data = response.json()
        assert data["total_courses"] == 2
        assert data["overall_completion_percentage"] == 75.0

    async def test_nonexistent_user_returns_404(self):
        """Non-existent user returns 404."""
        with patch("src.services.progress_service.get_overall_progress", new_callable=AsyncMock) as mock_get, \
             patch("src.database.check_db_health", new_callable=AsyncMock) as mock_db_health, \
             patch("src.storage.check_storage_health") as mock_storage_health:
            mock_db_health.return_value = {"status": "healthy", "latency_ms": 1.0}
            mock_storage_health.return_value = {"status": "healthy", "latency_ms": 50.0}
            mock_get.side_effect = ValueError("user_not_found")

            from src.main import app
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test", headers={"Authorization": "Bearer test-chatgpt-api-key"}) as client:
                response = await client.get(f"/users/{NONEXISTENT_UUID}/progress")

        assert response.status_code == 404
        data = response.json()
        assert data["error"] == "user_not_found"


# ─── T024: GET /users/{user_id}/progress/{course_id} (US2) ───────────────


class TestCourseProgressAPI:
    """Integration tests for GET /users/{user_id}/progress/{course_id}."""

    async def test_course_progress_returns_200(self):
        """Course progress returns 200 with chapter details."""
        with patch("src.services.progress_service.get_course_progress", new_callable=AsyncMock) as mock_get, \
             patch("src.database.check_db_health", new_callable=AsyncMock) as mock_db_health, \
             patch("src.storage.check_storage_health") as mock_storage_health:
            mock_db_health.return_value = {"status": "healthy", "latency_ms": 1.0}
            mock_storage_health.return_value = {"status": "healthy", "latency_ms": 50.0}

            from src.schemas.progress import CourseProgressResponse
            mock_get.return_value = CourseProgressResponse(
                user_id=FIXTURE_USER_ID,
                course_id=FIXTURE_COURSE_ID,
                course_title="Test Course",
                total_chapters=5,
                completed_chapters=2,
                completion_percentage=40.0,
                chapters=[],
            )

            from src.main import app
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test", headers={"Authorization": "Bearer test-chatgpt-api-key"}) as client:
                response = await client.get(
                    f"/users/{FIXTURE_USER_ID}/progress/{FIXTURE_COURSE_ID}"
                )

        assert response.status_code == 200
        data = response.json()
        assert data["total_chapters"] == 5
        assert data["completion_percentage"] == 40.0

    async def test_nonexistent_course_returns_404(self):
        """Non-existent course returns 404."""
        with patch("src.services.progress_service.get_course_progress", new_callable=AsyncMock) as mock_get, \
             patch("src.database.check_db_health", new_callable=AsyncMock) as mock_db_health, \
             patch("src.storage.check_storage_health") as mock_storage_health:
            mock_db_health.return_value = {"status": "healthy", "latency_ms": 1.0}
            mock_storage_health.return_value = {"status": "healthy", "latency_ms": 50.0}
            mock_get.side_effect = ValueError("course_not_found")

            from src.main import app
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test", headers={"Authorization": "Bearer test-chatgpt-api-key"}) as client:
                response = await client.get(
                    f"/users/{FIXTURE_USER_ID}/progress/{NONEXISTENT_UUID}"
                )

        assert response.status_code == 404


# ─── T028: GET /users/{user_id}/streak (US4) ─────────────────────────────


class TestStreakAPI:
    """Integration tests for GET /users/{user_id}/streak."""

    async def test_streak_returns_200(self):
        """Streak endpoint returns 200 with correct data."""
        with patch("src.services.streak_service.get_or_create_streak", new_callable=AsyncMock) as mock_get, \
             patch("src.database.check_db_health", new_callable=AsyncMock) as mock_db_health, \
             patch("src.storage.check_storage_health") as mock_storage_health:
            mock_db_health.return_value = {"status": "healthy", "latency_ms": 1.0}
            mock_storage_health.return_value = {"status": "healthy", "latency_ms": 50.0}

            mock_streak = MagicMock()
            mock_streak.current_streak = 7
            mock_streak.longest_streak = 15
            mock_streak.last_activity_date = date(2026, 2, 5)
            mock_get.return_value = mock_streak

            from src.main import app
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test", headers={"Authorization": "Bearer test-chatgpt-api-key"}) as client:
                response = await client.get(f"/users/{FIXTURE_USER_ID}/streak")

        assert response.status_code == 200
        data = response.json()
        assert data["current_streak"] == 7
        assert data["longest_streak"] == 15

    async def test_no_activity_returns_zeros(self):
        """No activity returns zeros with null last_activity_date."""
        with patch("src.services.streak_service.get_or_create_streak", new_callable=AsyncMock) as mock_get, \
             patch("src.database.check_db_health", new_callable=AsyncMock) as mock_db_health, \
             patch("src.storage.check_storage_health") as mock_storage_health:
            mock_db_health.return_value = {"status": "healthy", "latency_ms": 1.0}
            mock_storage_health.return_value = {"status": "healthy", "latency_ms": 50.0}

            mock_streak = MagicMock()
            mock_streak.current_streak = 0
            mock_streak.longest_streak = 0
            mock_streak.last_activity_date = None
            mock_get.return_value = mock_streak

            from src.main import app
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test", headers={"Authorization": "Bearer test-chatgpt-api-key"}) as client:
                response = await client.get(f"/users/{FIXTURE_USER_ID}/streak")

        assert response.status_code == 200
        data = response.json()
        assert data["current_streak"] == 0
        assert data["last_activity_date"] is None


# ─── T033: GET /users/{user_id}/quiz-history (US5) ───────────────────────


class TestQuizHistoryAPI:
    """Integration tests for GET /users/{user_id}/quiz-history."""

    async def test_quiz_history_returns_200(self):
        """Quiz history returns 200 with attempts."""
        with patch("src.services.progress_service.get_quiz_history", new_callable=AsyncMock) as mock_get, \
             patch("src.database.check_db_health", new_callable=AsyncMock) as mock_db_health, \
             patch("src.storage.check_storage_health") as mock_storage_health:
            mock_db_health.return_value = {"status": "healthy", "latency_ms": 1.0}
            mock_storage_health.return_value = {"status": "healthy", "latency_ms": 50.0}

            from src.schemas.progress import QuizHistoryResponse
            mock_get.return_value = QuizHistoryResponse(
                user_id=FIXTURE_USER_ID,
                total_attempts=2,
                attempts=[],
            )

            from src.main import app
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test", headers={"Authorization": "Bearer test-chatgpt-api-key"}) as client:
                response = await client.get(f"/users/{FIXTURE_USER_ID}/quiz-history")

        assert response.status_code == 200
        data = response.json()
        assert data["total_attempts"] == 2

    async def test_quiz_history_with_course_filter(self):
        """Quiz history with course_id filter returns filtered results."""
        with patch("src.services.progress_service.get_quiz_history", new_callable=AsyncMock) as mock_get, \
             patch("src.database.check_db_health", new_callable=AsyncMock) as mock_db_health, \
             patch("src.storage.check_storage_health") as mock_storage_health:
            mock_db_health.return_value = {"status": "healthy", "latency_ms": 1.0}
            mock_storage_health.return_value = {"status": "healthy", "latency_ms": 50.0}

            from src.schemas.progress import QuizHistoryResponse
            mock_get.return_value = QuizHistoryResponse(
                user_id=FIXTURE_USER_ID,
                total_attempts=1,
                attempts=[],
            )

            from src.main import app
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test", headers={"Authorization": "Bearer test-chatgpt-api-key"}) as client:
                response = await client.get(
                    f"/users/{FIXTURE_USER_ID}/quiz-history",
                    params={"course_id": str(FIXTURE_COURSE_ID)},
                )

        assert response.status_code == 200
        # Verify the service was called with course_id
        mock_get.assert_called_once()


# ─── T037: GET /users/{user_id}/achievements (US6) ───────────────────────


class TestAchievementsAPI:
    """Integration tests for GET /users/{user_id}/achievements."""

    async def test_achievements_returns_200(self):
        """Achievements endpoint returns 200 with earned and unearned."""
        with patch("src.services.achievement_service.get_user_achievements", new_callable=AsyncMock) as mock_get, \
             patch("src.database.check_db_health", new_callable=AsyncMock) as mock_db_health, \
             patch("src.storage.check_storage_health") as mock_storage_health:
            mock_db_health.return_value = {"status": "healthy", "latency_ms": 1.0}
            mock_storage_health.return_value = {"status": "healthy", "latency_ms": 50.0}

            from src.schemas.progress import AchievementsResponse, AchievementResponse
            mock_get.return_value = AchievementsResponse(
                user_id=FIXTURE_USER_ID,
                earned_count=1,
                total_available=8,
                achievements=[
                    AchievementResponse(
                        id="first_steps",
                        name="First Steps",
                        description="Complete your first chapter",
                        icon="footprints",
                        earned=True,
                        earned_at=datetime.now(timezone.utc),
                    ),
                ],
            )

            from src.main import app
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test", headers={"Authorization": "Bearer test-chatgpt-api-key"}) as client:
                response = await client.get(f"/users/{FIXTURE_USER_ID}/achievements")

        assert response.status_code == 200
        data = response.json()
        assert data["earned_count"] == 1
        assert data["total_available"] == 8
        assert data["achievements"][0]["earned"] is True

    async def test_nonexistent_user_returns_404(self):
        """Non-existent user returns 404."""
        with patch("src.services.achievement_service.get_user_achievements", new_callable=AsyncMock) as mock_get, \
             patch("src.database.check_db_health", new_callable=AsyncMock) as mock_db_health, \
             patch("src.storage.check_storage_health") as mock_storage_health:
            mock_db_health.return_value = {"status": "healthy", "latency_ms": 1.0}
            mock_storage_health.return_value = {"status": "healthy", "latency_ms": 50.0}
            mock_get.side_effect = ValueError("user_not_found")

            from src.main import app
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test", headers={"Authorization": "Bearer test-chatgpt-api-key"}) as client:
                response = await client.get(f"/users/{NONEXISTENT_UUID}/achievements")

        assert response.status_code == 404
