"""
Unit tests for UsageService — ceiling enforcement and usage logging.
TDD RED phase: Tests must FAIL before implementation.
"""
from datetime import datetime, timezone, timedelta, date
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from src.models.user import SubscriptionTier
from src.services.usage_service import UsageService, CeilingStatus


class TestCheckCeiling:
    """Test ceiling enforcement logic."""

    @pytest.mark.asyncio
    async def test_normal_when_below_80_percent(self):
        """Usage < 80% -> NORMAL status."""
        service = UsageService()
        # Mock: $2.00 spent out of $5.00 limit = 40%
        result = await service.check_ceiling(
            current_usage=Decimal("2.00"),
            monthly_limit=Decimal("5.00"),
            warning_threshold_pct=80,
        )
        assert result.status == "normal"
        assert result.usage_pct < 80

    @pytest.mark.asyncio
    async def test_warning_when_80_to_99_percent(self):
        """Usage 80-99% -> WARNING status."""
        service = UsageService()
        # Mock: $4.50 spent out of $5.00 limit = 90%
        result = await service.check_ceiling(
            current_usage=Decimal("4.50"),
            monthly_limit=Decimal("5.00"),
            warning_threshold_pct=80,
        )
        assert result.status == "warning"
        assert 80 <= result.usage_pct < 100

    @pytest.mark.asyncio
    async def test_blocked_when_at_100_percent(self):
        """Usage >= 100% -> BLOCKED status."""
        service = UsageService()
        # Mock: $5.00 spent out of $5.00 limit = 100%
        result = await service.check_ceiling(
            current_usage=Decimal("5.00"),
            monthly_limit=Decimal("5.00"),
            warning_threshold_pct=80,
        )
        assert result.status == "blocked"
        assert result.usage_pct >= 100

    @pytest.mark.asyncio
    async def test_blocked_when_over_100_percent(self):
        """Usage > 100% (slight overshoot) -> BLOCKED status."""
        service = UsageService()
        result = await service.check_ceiling(
            current_usage=Decimal("5.10"),
            monthly_limit=Decimal("5.00"),
            warning_threshold_pct=80,
        )
        assert result.status == "blocked"

    @pytest.mark.asyncio
    async def test_exactly_at_warning_threshold(self):
        """Usage exactly at 80% -> WARNING."""
        service = UsageService()
        result = await service.check_ceiling(
            current_usage=Decimal("4.00"),
            monthly_limit=Decimal("5.00"),
            warning_threshold_pct=80,
        )
        assert result.status == "warning"
        assert result.usage_pct == 80.0


class TestLogUsage:
    """Test usage record creation."""

    def test_log_usage_creates_record(self):
        """log_usage returns a usage record dict with correct values."""
        service = UsageService()
        record = service.create_usage_record(
            user_id=uuid4(),
            feature="adaptive_path",
            input_tokens=800,
            output_tokens=400,
            cost_usd=Decimal("0.0084"),
            model_id="claude-sonnet",
        )
        assert record["feature"] == "adaptive_path"
        assert record["input_tokens"] == 800
        assert record["output_tokens"] == 400
        assert record["cost_usd"] == Decimal("0.0084")
        assert record["model_id"] == "claude-sonnet"


class TestBillingCycle:
    """Test billing cycle date computation."""

    def test_cycle_start_for_mid_month_subscription(self):
        """Subscription starting on 15th: cycle_start = 15th of current month."""
        service = UsageService()
        sub_start = date(2026, 1, 15)
        today = date(2026, 2, 20)
        cycle_start, cycle_end = service.compute_billing_cycle(sub_start, today)
        assert cycle_start == date(2026, 2, 15)
        assert cycle_end == date(2026, 3, 14)

    def test_cycle_start_for_first_of_month(self):
        """Subscription starting on 1st: cycle = 1st to end of month."""
        service = UsageService()
        sub_start = date(2026, 1, 1)
        today = date(2026, 2, 10)
        cycle_start, cycle_end = service.compute_billing_cycle(sub_start, today)
        assert cycle_start == date(2026, 2, 1)
        assert cycle_end == date(2026, 2, 28)

    def test_new_billing_cycle_resets(self):
        """After cycle reset, usage is recalculated for new cycle period."""
        service = UsageService()
        sub_start = date(2026, 1, 15)
        # Day after cycle end should be in next cycle
        today = date(2026, 3, 15)
        cycle_start, cycle_end = service.compute_billing_cycle(sub_start, today)
        assert cycle_start == date(2026, 3, 15)
