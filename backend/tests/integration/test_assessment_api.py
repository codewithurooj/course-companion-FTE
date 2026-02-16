"""
Integration tests for LLM-Graded Assessment — full endpoint tests.
All LLM calls mocked — zero real API calls.
"""
import json
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timezone, timedelta
from uuid import uuid4

import pytest

from src.main import app
from src.models.user import SubscriptionTier
from src.api.premium.dependencies import get_current_user


# ─── Constants ────────────────────────────────────────────────────────────────

AUTH_HEADERS = {"Authorization": "Bearer test-chatgpt-api-key"}

VALID_ASSESSMENT_BODY = {
    "question": "Explain how recursion works with an example.",
    "student_answer": (
        "Recursion is when a function calls itself. "
        "For example, factorial(n) = n * factorial(n-1) with base case factorial(1) = 1."
    ),
    "rubric": (
        "Must explain self-referential function calls (2pts), "
        "base case (2pts), provide working example (3pts), "
        "explain call stack (3pts)"
    ),
    "max_points": 10,
}

MOCK_LLM_JSON = json.dumps({
    "score": 7,
    "feedback": "Good understanding of recursion fundamentals.",
    "strengths": ["Correctly defined recursion", "Provided factorial example"],
    "areas_to_improve": ["Explain call stack mechanism"],
    "model_answer": "Recursion is a programming technique where a function calls itself.",
})


# ─── Helpers ──────────────────────────────────────────────────────────────────


def _make_user(tier: SubscriptionTier, user_id=None, expires_days=30):
    user = MagicMock()
    user.id = user_id or uuid4()
    user.email = f"{tier.value}@example.com"
    user.display_name = f"{tier.value.title()} User"
    user.subscription_tier = tier
    if tier in (SubscriptionTier.PRO, SubscriptionTier.TEAM, SubscriptionTier.PREMIUM):
        user.subscription_expires_at = datetime.now(timezone.utc) + timedelta(days=expires_days)
    else:
        user.subscription_expires_at = None
    return user


def _mock_llm_service():
    from src.services.llm_service import LLMResponse
    mock_resp = LLMResponse(text=MOCK_LLM_JSON, input_tokens=800, output_tokens=700)
    service = AsyncMock()
    service.generate = AsyncMock(return_value=mock_resp)
    return service


def _success_patches(usage_count=0):
    """Return context managers for a successful assessment flow."""
    return (
        patch("src.services.assessment_service.get_llm_service", return_value=_mock_llm_service()),
        patch("src.services.assessment_service.get_daily_usage_count", new_callable=AsyncMock, return_value=usage_count),
        patch("src.services.assessment_service.log_assessment", new_callable=AsyncMock),
    )


# ─── US2: Premium Access Gating (T011-T014) ─────────────────────────────────


class TestUS2AccessGating:

    @pytest.mark.asyncio
    async def test_free_user_gets_403(self, client):
        """T011"""
        app.dependency_overrides[get_current_user] = lambda: _make_user(SubscriptionTier.FREE)
        try:
            response = await client.post("/premium/assess", json=VALID_ASSESSMENT_BODY, headers=AUTH_HEADERS)
            assert response.status_code == 403
            data = response.json()
            assert data["detail"]["error"]["code"] == "INSUFFICIENT_TIER"
            assert data["detail"]["error"]["details"]["current_tier"] == "free"
        finally:
            app.dependency_overrides.pop(get_current_user, None)

    @pytest.mark.asyncio
    async def test_premium_user_gets_403(self, client):
        """T012"""
        app.dependency_overrides[get_current_user] = lambda: _make_user(SubscriptionTier.PREMIUM)
        try:
            response = await client.post("/premium/assess", json=VALID_ASSESSMENT_BODY, headers=AUTH_HEADERS)
            assert response.status_code == 403
            assert response.json()["detail"]["error"]["details"]["current_tier"] == "premium"
        finally:
            app.dependency_overrides.pop(get_current_user, None)

    @pytest.mark.asyncio
    async def test_pro_user_gets_200(self, client):
        """T013"""
        app.dependency_overrides[get_current_user] = lambda: _make_user(SubscriptionTier.PRO)
        try:
            p1, p2, p3 = _success_patches()
            with p1, p2, p3:
                response = await client.post("/premium/assess", json=VALID_ASSESSMENT_BODY, headers=AUTH_HEADERS)
            assert response.status_code == 200
        finally:
            app.dependency_overrides.pop(get_current_user, None)

    @pytest.mark.asyncio
    async def test_team_user_gets_200(self, client):
        """T014"""
        app.dependency_overrides[get_current_user] = lambda: _make_user(SubscriptionTier.TEAM)
        try:
            p1, p2, p3 = _success_patches()
            with p1, p2, p3:
                response = await client.post("/premium/assess", json=VALID_ASSESSMENT_BODY, headers=AUTH_HEADERS)
            assert response.status_code == 200
        finally:
            app.dependency_overrides.pop(get_current_user, None)


# ─── US1: Core LLM Grading (T021-T025) ──────────────────────────────────────


class TestUS1CoreGrading:

    @pytest.mark.asyncio
    async def test_valid_assessment_returns_full_result(self, client):
        """T021: Pro user -> 200 with all 7 required fields, evaluation_method=llm."""
        app.dependency_overrides[get_current_user] = lambda: _make_user(SubscriptionTier.PRO)
        try:
            p1, p2, p3 = _success_patches()
            with p1, p2, p3:
                response = await client.post("/premium/assess", json=VALID_ASSESSMENT_BODY, headers=AUTH_HEADERS)
            assert response.status_code == 200
            data = response.json()
            for field in ("score", "feedback", "strengths", "areas_to_improve", "model_answer", "remaining_assessments", "evaluation_method"):
                assert field in data, f"Missing field: {field}"
            assert 0 <= data["score"] <= 10
            assert data["evaluation_method"] == "llm"
            assert isinstance(data["strengths"], list)
            assert isinstance(data["areas_to_improve"], list)
        finally:
            app.dependency_overrides.pop(get_current_user, None)

    @pytest.mark.asyncio
    async def test_missing_question_returns_422(self, client):
        """T022"""
        app.dependency_overrides[get_current_user] = lambda: _make_user(SubscriptionTier.PRO)
        try:
            body = {k: v for k, v in VALID_ASSESSMENT_BODY.items() if k != "question"}
            response = await client.post("/premium/assess", json=body, headers=AUTH_HEADERS)
            assert response.status_code == 422
        finally:
            app.dependency_overrides.pop(get_current_user, None)

    @pytest.mark.asyncio
    async def test_empty_student_answer_returns_422(self, client):
        """T023"""
        app.dependency_overrides[get_current_user] = lambda: _make_user(SubscriptionTier.PRO)
        try:
            body = {**VALID_ASSESSMENT_BODY, "student_answer": ""}
            response = await client.post("/premium/assess", json=body, headers=AUTH_HEADERS)
            assert response.status_code == 422
        finally:
            app.dependency_overrides.pop(get_current_user, None)

    @pytest.mark.asyncio
    async def test_student_answer_over_4000_chars_returns_422(self, client):
        """T024"""
        app.dependency_overrides[get_current_user] = lambda: _make_user(SubscriptionTier.PRO)
        try:
            body = {**VALID_ASSESSMENT_BODY, "student_answer": "x" * 4001}
            response = await client.post("/premium/assess", json=body, headers=AUTH_HEADERS)
            assert response.status_code == 422
        finally:
            app.dependency_overrides.pop(get_current_user, None)

    @pytest.mark.asyncio
    async def test_max_points_zero_returns_422(self, client):
        """T025a"""
        app.dependency_overrides[get_current_user] = lambda: _make_user(SubscriptionTier.PRO)
        try:
            body = {**VALID_ASSESSMENT_BODY, "max_points": 0}
            response = await client.post("/premium/assess", json=body, headers=AUTH_HEADERS)
            assert response.status_code == 422
        finally:
            app.dependency_overrides.pop(get_current_user, None)

    @pytest.mark.asyncio
    async def test_max_points_101_returns_422(self, client):
        """T025b"""
        app.dependency_overrides[get_current_user] = lambda: _make_user(SubscriptionTier.PRO)
        try:
            body = {**VALID_ASSESSMENT_BODY, "max_points": 101}
            response = await client.post("/premium/assess", json=body, headers=AUTH_HEADERS)
            assert response.status_code == 422
        finally:
            app.dependency_overrides.pop(get_current_user, None)


# ─── US3: Rate Limiting (T036-T039) ──────────────────────────────────────────


class TestUS3RateLimiting:

    @pytest.mark.asyncio
    async def test_pro_at_9_submits_10th_remaining_0(self, client):
        """T036"""
        app.dependency_overrides[get_current_user] = lambda: _make_user(SubscriptionTier.PRO)
        try:
            p1, p2, p3 = _success_patches(usage_count=9)
            with p1, p2, p3:
                response = await client.post("/premium/assess", json=VALID_ASSESSMENT_BODY, headers=AUTH_HEADERS)
            assert response.status_code == 200
            assert response.json()["remaining_assessments"] == 0
        finally:
            app.dependency_overrides.pop(get_current_user, None)

    @pytest.mark.asyncio
    async def test_pro_at_10_gets_429(self, client):
        """T037"""
        app.dependency_overrides[get_current_user] = lambda: _make_user(SubscriptionTier.PRO)
        try:
            with patch("src.services.assessment_service.get_daily_usage_count", new_callable=AsyncMock, return_value=10):
                response = await client.post("/premium/assess", json=VALID_ASSESSMENT_BODY, headers=AUTH_HEADERS)
            assert response.status_code == 429
            data = response.json()
            assert data["detail"]["error"]["code"] == "RATE_LIMIT_EXCEEDED"
            assert data["detail"]["error"]["details"]["daily_limit"] == 10
            assert data["detail"]["error"]["details"]["used_today"] == 10
        finally:
            app.dependency_overrides.pop(get_current_user, None)

    @pytest.mark.asyncio
    async def test_team_at_19_submits_20th_remaining_0(self, client):
        """T038"""
        app.dependency_overrides[get_current_user] = lambda: _make_user(SubscriptionTier.TEAM)
        try:
            p1, p2, p3 = _success_patches(usage_count=19)
            with p1, p2, p3:
                response = await client.post("/premium/assess", json=VALID_ASSESSMENT_BODY, headers=AUTH_HEADERS)
            assert response.status_code == 200
            assert response.json()["remaining_assessments"] == 0
        finally:
            app.dependency_overrides.pop(get_current_user, None)

    @pytest.mark.asyncio
    async def test_team_at_20_gets_429(self, client):
        """T039"""
        app.dependency_overrides[get_current_user] = lambda: _make_user(SubscriptionTier.TEAM)
        try:
            with patch("src.services.assessment_service.get_daily_usage_count", new_callable=AsyncMock, return_value=20):
                response = await client.post("/premium/assess", json=VALID_ASSESSMENT_BODY, headers=AUTH_HEADERS)
            assert response.status_code == 429
            assert response.json()["detail"]["error"]["details"]["daily_limit"] == 20
        finally:
            app.dependency_overrides.pop(get_current_user, None)


# ─── US4: Graceful Fallback (T048-T049) ──────────────────────────────────────


class TestUS4GracefulFallback:

    @pytest.mark.asyncio
    async def test_llm_timeout_returns_fallback(self, client):
        """T048: LLM timeout -> 200 with rule-based-fallback."""
        import asyncio
        app.dependency_overrides[get_current_user] = lambda: _make_user(SubscriptionTier.PRO)
        timeout_svc = AsyncMock()
        timeout_svc.generate = AsyncMock(side_effect=asyncio.TimeoutError())
        try:
            with patch("src.services.assessment_service.get_llm_service", return_value=timeout_svc), \
                 patch("src.services.assessment_service.get_daily_usage_count", new_callable=AsyncMock, return_value=0), \
                 patch("src.services.assessment_service.log_assessment", new_callable=AsyncMock):
                response = await client.post("/premium/assess", json=VALID_ASSESSMENT_BODY, headers=AUTH_HEADERS)
            assert response.status_code == 200
            data = response.json()
            assert data["evaluation_method"] == "rule-based-fallback"
            assert "simplified method" in data["feedback"]
        finally:
            app.dependency_overrides.pop(get_current_user, None)

    @pytest.mark.asyncio
    async def test_llm_exception_returns_fallback(self, client):
        """T049: LLM exception -> 200 with rule-based-fallback."""
        from src.services.llm_service import LLMServiceError
        app.dependency_overrides[get_current_user] = lambda: _make_user(SubscriptionTier.PRO)
        error_svc = AsyncMock()
        error_svc.generate = AsyncMock(side_effect=LLMServiceError("API error"))
        try:
            with patch("src.services.assessment_service.get_llm_service", return_value=error_svc), \
                 patch("src.services.assessment_service.get_daily_usage_count", new_callable=AsyncMock, return_value=0), \
                 patch("src.services.assessment_service.log_assessment", new_callable=AsyncMock):
                response = await client.post("/premium/assess", json=VALID_ASSESSMENT_BODY, headers=AUTH_HEADERS)
            assert response.status_code == 200
            assert response.json()["evaluation_method"] == "rule-based-fallback"
        finally:
            app.dependency_overrides.pop(get_current_user, None)
