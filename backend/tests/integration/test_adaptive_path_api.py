"""
Integration tests for POST /premium/adaptive-path (US1).
TDD RED phase: Tests must FAIL before full implementation.
All LLM calls mocked — zero real API calls.
"""
from datetime import datetime, timezone, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from src.models.user import User, SubscriptionTier
from src.api.premium.dependencies import get_current_user
from src.schemas.premium import AdaptivePathResponse, RecommendedChapter
from src.services.llm_service import LLMResponse, LLMServiceError


ADAPTIVE_PATH_URL = "/premium/adaptive-path"


def _make_pro_user():
    user = MagicMock(spec=User)
    user.id = uuid4()
    user.subscription_tier = SubscriptionTier.PRO
    user.subscription_expires_at = datetime.now(timezone.utc) + timedelta(days=30)
    return user


def _mock_llm_success():
    """Returns a mock LLM response with valid JSON."""
    import json
    ch_id = str(uuid4())
    return LLMResponse(
        text=json.dumps({
            "recommended_chapters": [
                {
                    "chapter_id": ch_id,
                    "chapter_title": "Python Basics",
                    "priority": 1,
                    "reason": "Low score indicates gaps in fundamentals",
                }
            ],
            "focus_areas": ["variable types", "control flow"],
            "estimated_study_time_minutes": 45,
            "reasoning": "Based on your quiz results, you should focus on fundamentals.",
        }),
        input_tokens=800,
        output_tokens=400,
    )


class TestAdaptivePathAPI:
    """Integration tests for the adaptive path generation endpoint."""

    @pytest.mark.asyncio
    async def test_pro_user_with_sufficient_data_gets_path(self, client):
        """Pro user with >=2 quizzes -> 200 with recommendations."""
        from src.main import app
        mock_user = _make_pro_user()
        app.dependency_overrides[get_current_user] = lambda: mock_user

        # Create a proper AdaptivePathResponse to return
        response_obj = AdaptivePathResponse(
            recommended_chapters=[
                RecommendedChapter(
                    chapter_id=uuid4(),
                    chapter_title="Python Basics",
                    priority=1,
                    reason="Low score",
                ),
            ],
            focus_areas=["variable types", "control flow"],
            estimated_study_time_minutes=45,
            reasoning="Based on your quiz results...",
            generated_at=datetime.now(timezone.utc),
        )

        with patch(
            "src.api.premium.adaptive_path.get_adaptive_path_service",
        ) as mock_svc_getter:
            mock_svc = AsyncMock()
            mock_svc.generate_path = AsyncMock(return_value=response_obj)
            mock_svc_getter.return_value = mock_svc
            try:
                response = await client.post(
                    ADAPTIVE_PATH_URL,
                    json={},
                    headers={"Authorization": "Bearer test-chatgpt-api-key"},
                )
                assert response.status_code == 200
                data = response.json()
                assert "recommended_chapters" in data
                assert "focus_areas" in data
                assert "reasoning" in data
                assert "estimated_study_time_minutes" in data
                assert "generated_at" in data
                assert len(data["recommended_chapters"]) > 0
            finally:
                app.dependency_overrides.pop(get_current_user, None)

    @pytest.mark.asyncio
    async def test_pro_user_no_quizzes_gets_422(self, client):
        """Pro user with 0 quizzes -> 422 insufficient data."""
        from src.main import app
        mock_user = _make_pro_user()
        app.dependency_overrides[get_current_user] = lambda: mock_user

        with patch(
            "src.api.premium.adaptive_path.get_adaptive_path_service",
        ) as mock_svc_getter:
            mock_svc = AsyncMock()
            mock_svc.generate_path = AsyncMock(
                side_effect=ValueError("Insufficient quiz data: 0 quizzes completed, minimum 2 required.")
            )
            mock_svc_getter.return_value = mock_svc
            try:
                response = await client.post(
                    ADAPTIVE_PATH_URL,
                    json={},
                    headers={"Authorization": "Bearer test-chatgpt-api-key"},
                )
                assert response.status_code == 422
                data = response.json()
                assert data["error"] == "insufficient_data"
                assert data["minimum_quizzes_required"] == 2
            finally:
                app.dependency_overrides.pop(get_current_user, None)

    @pytest.mark.asyncio
    async def test_pro_user_mastered_all_gets_congratulations(self, client):
        """Pro user mastered all (90%+) -> 200 with congratulations response."""
        from src.main import app
        mock_user = _make_pro_user()
        app.dependency_overrides[get_current_user] = lambda: mock_user

        congratulations_response = AdaptivePathResponse(
            recommended_chapters=[],
            focus_areas=[],
            estimated_study_time_minutes=0,
            reasoning="Congratulations! You've mastered all assessed content with scores of 90% or above.",
            generated_at=datetime.now(timezone.utc),
        )

        with patch(
            "src.api.premium.adaptive_path.get_adaptive_path_service",
        ) as mock_svc_getter:
            mock_svc = AsyncMock()
            mock_svc.generate_path = AsyncMock(return_value=congratulations_response)
            mock_svc_getter.return_value = mock_svc
            try:
                response = await client.post(
                    ADAPTIVE_PATH_URL,
                    json={},
                    headers={"Authorization": "Bearer test-chatgpt-api-key"},
                )
                assert response.status_code == 200
                data = response.json()
                assert "Congratulations" in data["reasoning"]
                assert data["recommended_chapters"] == []
            finally:
                app.dependency_overrides.pop(get_current_user, None)

    @pytest.mark.asyncio
    async def test_llm_unavailable_returns_503(self, client):
        """LLM service unavailable -> 503."""
        from src.main import app
        mock_user = _make_pro_user()
        app.dependency_overrides[get_current_user] = lambda: mock_user

        with patch(
            "src.api.premium.adaptive_path.get_adaptive_path_service",
        ) as mock_svc_getter:
            mock_svc = AsyncMock()
            mock_svc.generate_path = AsyncMock(
                side_effect=LLMServiceError("AI service unavailable", retry_after=30)
            )
            mock_svc_getter.return_value = mock_svc
            try:
                response = await client.post(
                    ADAPTIVE_PATH_URL,
                    json={},
                    headers={"Authorization": "Bearer test-chatgpt-api-key"},
                )
                assert response.status_code == 503
                data = response.json()
                assert data["error"] == "ai_service_unavailable"
            finally:
                app.dependency_overrides.pop(get_current_user, None)
