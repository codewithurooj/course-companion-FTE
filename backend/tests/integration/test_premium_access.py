"""
Integration tests for premium access gating (US2).
TDD RED phase: Tests must FAIL before implementation.
Verifies that /premium/* endpoints enforce Pro-tier access control.
"""
from datetime import datetime, timezone, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from src.models.user import User, SubscriptionTier
from src.api.premium.dependencies import get_current_user


# ─── T017: Premium Access Gating Integration Tests ──────────────────────────

PREMIUM_ADAPTIVE_PATH_URL = "/premium/adaptive-path"


def _make_user(tier: SubscriptionTier, expires_at=None):
    """Create a mock user with the given tier."""
    user = MagicMock(spec=User)
    user.id = uuid4()
    user.subscription_tier = tier
    user.subscription_expires_at = expires_at
    return user


class TestPremiumAccessGating:
    """Test that premium endpoints enforce Pro-tier access control."""

    @pytest.mark.asyncio
    async def test_free_user_denied_with_upgrade_prompt(self, client):
        """Free user -> 403 with upgrade prompt."""
        from src.main import app
        mock_user = _make_user(SubscriptionTier.FREE)
        app.dependency_overrides[get_current_user] = lambda: mock_user
        try:
            response = await client.post(
                PREMIUM_ADAPTIVE_PATH_URL,
                json={},
                headers={"Authorization": "Bearer test-chatgpt-api-key"},
            )
            assert response.status_code == 403
            data = response.json()
            assert data["detail"]["error"] == "premium_access_denied"
            assert data["detail"]["required_tier"] == "pro"
            assert "upgrade_prompt" in data["detail"]
            assert data["detail"]["renewal_required"] is False
        finally:
            app.dependency_overrides.pop(get_current_user, None)

    @pytest.mark.asyncio
    async def test_premium_user_denied_explaining_pro_required(self, client):
        """Premium user -> 403 explaining Pro-tier required."""
        from src.main import app
        mock_user = _make_user(SubscriptionTier.PREMIUM)
        app.dependency_overrides[get_current_user] = lambda: mock_user
        try:
            response = await client.post(
                PREMIUM_ADAPTIVE_PATH_URL,
                json={},
                headers={"Authorization": "Bearer test-chatgpt-api-key"},
            )
            assert response.status_code == 403
            data = response.json()
            assert data["detail"]["error"] == "premium_access_denied"
            assert data["detail"]["required_tier"] == "pro"
        finally:
            app.dependency_overrides.pop(get_current_user, None)

    @pytest.mark.asyncio
    async def test_pro_user_active_subscription_allowed(self, client):
        """Pro user with active subscription -> not 403 (access granted past gating)."""
        from src.main import app
        mock_user = _make_user(
            SubscriptionTier.PRO,
            expires_at=datetime.now(timezone.utc) + timedelta(days=30),
        )
        app.dependency_overrides[get_current_user] = lambda: mock_user

        # Mock the adaptive path service to avoid full implementation
        with patch(
            "src.api.premium.adaptive_path.get_adaptive_path_service",
        ) as mock_svc_getter:
            mock_svc = AsyncMock()
            mock_svc.generate_path = AsyncMock(
                return_value=MagicMock(
                    recommended_chapters=[],
                    focus_areas=[],
                    estimated_study_time_minutes=0,
                    reasoning="test",
                    generated_at=datetime.now(timezone.utc),
                    usage_warning=None,
                    model_dump=lambda: {
                        "recommended_chapters": [],
                        "focus_areas": [],
                        "estimated_study_time_minutes": 0,
                        "reasoning": "test",
                        "generated_at": datetime.now(timezone.utc).isoformat(),
                        "usage_warning": None,
                    },
                )
            )
            mock_svc_getter.return_value = mock_svc
            try:
                response = await client.post(
                    PREMIUM_ADAPTIVE_PATH_URL,
                    json={},
                    headers={"Authorization": "Bearer test-chatgpt-api-key"},
                )
                # Should NOT be 403 — tier check passed
                assert response.status_code != 403
            finally:
                app.dependency_overrides.pop(get_current_user, None)

    @pytest.mark.asyncio
    async def test_expired_pro_user_denied_with_renewal(self, client):
        """Pro user with expired subscription -> 403 with renewal prompt."""
        from src.main import app
        mock_user = _make_user(
            SubscriptionTier.PRO,
            expires_at=datetime.now(timezone.utc) - timedelta(days=1),
        )
        app.dependency_overrides[get_current_user] = lambda: mock_user
        try:
            response = await client.post(
                PREMIUM_ADAPTIVE_PATH_URL,
                json={},
                headers={"Authorization": "Bearer test-chatgpt-api-key"},
            )
            assert response.status_code == 403
            data = response.json()
            assert data["detail"]["error"] == "premium_access_denied"
            assert data["detail"]["renewal_required"] is True
        finally:
            app.dependency_overrides.pop(get_current_user, None)
