"""
Integration tests for GET /premium/usage and GET /premium/usage/details (US3).
TDD RED phase: Tests must FAIL before implementation.
"""
from datetime import datetime, timezone, timedelta, date
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from src.models.user import User, SubscriptionTier
from src.api.premium.dependencies import get_current_user
from src.schemas.usage import UsageSummaryResponse, UsageDetailsResponse, UsageDetailRecord


def _make_pro_user():
    user = MagicMock(spec=User)
    user.id = uuid4()
    user.subscription_tier = SubscriptionTier.PRO
    user.subscription_expires_at = datetime.now(timezone.utc) + timedelta(days=30)
    return user


def _make_free_user():
    user = MagicMock(spec=User)
    user.id = uuid4()
    user.subscription_tier = SubscriptionTier.FREE
    user.subscription_expires_at = None
    return user


# ─── T038: GET /premium/usage integration tests ─────────────────────────────


class TestUsageSummaryAPI:
    """Test GET /premium/usage endpoint."""

    @pytest.mark.asyncio
    async def test_pro_user_with_usage_gets_summary(self, client):
        """Pro user with usage this month -> 200 with correct totals."""
        from src.main import app
        mock_user = _make_pro_user()
        app.dependency_overrides[get_current_user] = lambda: mock_user

        summary = UsageSummaryResponse(
            billing_cycle_start=date(2026, 2, 1),
            billing_cycle_end=date(2026, 2, 28),
            total_requests=5,
            total_input_tokens=4000,
            total_output_tokens=2000,
            total_cost_usd=0.045,
            monthly_limit_usd=5.00,
            remaining_usd=4.955,
            usage_percentage=0.9,
        )

        with patch(
            "src.api.premium.usage.get_usage_service",
        ) as mock_svc_getter:
            mock_svc = MagicMock()
            mock_svc.get_summary_response = MagicMock(return_value=summary)
            mock_svc_getter.return_value = mock_svc
            try:
                response = await client.get(
                    "/premium/usage",
                    headers={"Authorization": "Bearer test-chatgpt-api-key"},
                )
                assert response.status_code == 200
                data = response.json()
                assert data["total_requests"] == 5
                assert data["total_input_tokens"] == 4000
                assert data["remaining_usd"] == 4.955
            finally:
                app.dependency_overrides.pop(get_current_user, None)

    @pytest.mark.asyncio
    async def test_pro_user_no_usage_gets_zero_values(self, client):
        """Pro user with no usage -> 200 with zero values + full allowance."""
        from src.main import app
        mock_user = _make_pro_user()
        app.dependency_overrides[get_current_user] = lambda: mock_user

        summary = UsageSummaryResponse(
            billing_cycle_start=date(2026, 2, 1),
            billing_cycle_end=date(2026, 2, 28),
            total_requests=0,
            total_input_tokens=0,
            total_output_tokens=0,
            total_cost_usd=0.0,
            monthly_limit_usd=5.00,
            remaining_usd=5.00,
            usage_percentage=0.0,
        )

        with patch(
            "src.api.premium.usage.get_usage_service",
        ) as mock_svc_getter:
            mock_svc = MagicMock()
            mock_svc.get_summary_response = MagicMock(return_value=summary)
            mock_svc_getter.return_value = mock_svc
            try:
                response = await client.get(
                    "/premium/usage",
                    headers={"Authorization": "Bearer test-chatgpt-api-key"},
                )
                assert response.status_code == 200
                data = response.json()
                assert data["total_requests"] == 0
                assert data["remaining_usd"] == 5.00
            finally:
                app.dependency_overrides.pop(get_current_user, None)

    @pytest.mark.asyncio
    async def test_free_user_gets_403(self, client):
        """Free user -> 403."""
        from src.main import app
        mock_user = _make_free_user()
        app.dependency_overrides[get_current_user] = lambda: mock_user
        try:
            response = await client.get(
                "/premium/usage",
                headers={"Authorization": "Bearer test-chatgpt-api-key"},
            )
            assert response.status_code == 403
        finally:
            app.dependency_overrides.pop(get_current_user, None)


# ─── T039: GET /premium/usage/details integration tests ─────────────────────


class TestUsageDetailsAPI:
    """Test GET /premium/usage/details endpoint."""

    @pytest.mark.asyncio
    async def test_pro_user_gets_paginated_records(self, client):
        """Pro user -> paginated records sorted by date."""
        from src.main import app
        mock_user = _make_pro_user()
        app.dependency_overrides[get_current_user] = lambda: mock_user

        details = UsageDetailsResponse(
            records=[
                UsageDetailRecord(
                    id=uuid4(),
                    feature="adaptive_path",
                    input_tokens=800,
                    output_tokens=400,
                    cost_usd=0.009,
                    model_id="claude-sonnet",
                    created_at=datetime.now(timezone.utc),
                ),
            ],
            total=1,
            page=1,
            per_page=20,
        )

        with patch(
            "src.api.premium.usage.get_usage_service",
        ) as mock_svc_getter:
            mock_svc = MagicMock()
            mock_svc.get_details_response = MagicMock(return_value=details)
            mock_svc_getter.return_value = mock_svc
            try:
                response = await client.get(
                    "/premium/usage/details",
                    headers={"Authorization": "Bearer test-chatgpt-api-key"},
                )
                assert response.status_code == 200
                data = response.json()
                assert "records" in data
                assert data["total"] == 1
                assert data["page"] == 1
            finally:
                app.dependency_overrides.pop(get_current_user, None)

    @pytest.mark.asyncio
    async def test_pagination_params_work(self, client):
        """Pagination params (page=2, per_page=5) work correctly."""
        from src.main import app
        mock_user = _make_pro_user()
        app.dependency_overrides[get_current_user] = lambda: mock_user

        details = UsageDetailsResponse(
            records=[],
            total=10,
            page=2,
            per_page=5,
        )

        with patch(
            "src.api.premium.usage.get_usage_service",
        ) as mock_svc_getter:
            mock_svc = MagicMock()
            mock_svc.get_details_response = MagicMock(return_value=details)
            mock_svc_getter.return_value = mock_svc
            try:
                response = await client.get(
                    "/premium/usage/details?page=2&per_page=5",
                    headers={"Authorization": "Bearer test-chatgpt-api-key"},
                )
                assert response.status_code == 200
                data = response.json()
                assert data["page"] == 2
                assert data["per_page"] == 5
            finally:
                app.dependency_overrides.pop(get_current_user, None)
