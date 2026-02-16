"""
UsageService — token/cost tracking, ceiling enforcement, usage aggregation.
FR-009 (log every invocation), FR-011 (cost ceiling), FR-012 (warning at 80%), FR-014 (billing cycle reset).
"""
import calendar
import logging
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel

logger = logging.getLogger(__name__)


class CeilingStatus(BaseModel):
    """Result of a cost ceiling check."""
    status: str  # "normal", "warning", "blocked"
    usage_pct: float
    remaining_usd: Decimal


class UsageService:
    """Handles usage logging, ceiling checks, and billing cycle management."""

    async def check_ceiling(
        self,
        current_usage: Decimal,
        monthly_limit: Decimal,
        warning_threshold_pct: int = 80,
    ) -> CeilingStatus:
        """
        Check whether user is within, approaching, or past their cost ceiling.

        Returns:
            CeilingStatus with status (normal/warning/blocked), usage_pct, remaining.
        """
        if monthly_limit <= 0:
            return CeilingStatus(
                status="blocked", usage_pct=100.0, remaining_usd=Decimal("0.00")
            )

        usage_pct = float((current_usage / monthly_limit) * 100)
        remaining = max(monthly_limit - current_usage, Decimal("0.00"))

        if usage_pct >= 100:
            status = "blocked"
        elif usage_pct >= warning_threshold_pct:
            status = "warning"
        else:
            status = "normal"

        return CeilingStatus(
            status=status,
            usage_pct=round(usage_pct, 1),
            remaining_usd=remaining,
        )

    def create_usage_record(
        self,
        user_id: UUID,
        feature: str,
        input_tokens: int,
        output_tokens: int,
        cost_usd: Decimal,
        model_id: str,
        request_metadata: dict | None = None,
    ) -> dict:
        """
        Create a usage record dict (to be persisted to DB).

        Returns:
            Dict with all fields for UsageRecord creation.
        """
        return {
            "user_id": user_id,
            "feature": feature,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost_usd": cost_usd,
            "model_id": model_id,
            "request_metadata": request_metadata,
        }

    def compute_billing_cycle(
        self, subscription_start: date, today: date | None = None
    ) -> tuple[date, date]:
        """
        Compute the current billing cycle start and end dates.

        Based on the user's subscription start day-of-month.
        E.g., if subscribed on Jan 15, cycle runs 15th to 14th.
        """
        today = today or date.today()
        sub_day = subscription_start.day

        # Clamp day to max days in current month
        max_day = calendar.monthrange(today.year, today.month)[1]
        clamped_day = min(sub_day, max_day)

        cycle_start_this_month = date(today.year, today.month, clamped_day)

        if today >= cycle_start_this_month:
            cycle_start = cycle_start_this_month
        else:
            # We're before the cycle start day, so cycle started last month
            if today.month == 1:
                prev_year, prev_month = today.year - 1, 12
            else:
                prev_year, prev_month = today.year, today.month - 1
            max_day_prev = calendar.monthrange(prev_year, prev_month)[1]
            clamped_prev = min(sub_day, max_day_prev)
            cycle_start = date(prev_year, prev_month, clamped_prev)

        # Cycle end = day before next cycle start
        if cycle_start.month == 12:
            next_year, next_month = cycle_start.year + 1, 1
        else:
            next_year, next_month = cycle_start.year, cycle_start.month + 1
        max_day_next = calendar.monthrange(next_year, next_month)[1]
        clamped_next = min(sub_day, max_day_next)
        next_cycle_start = date(next_year, next_month, clamped_next)

        from datetime import timedelta
        cycle_end = next_cycle_start - timedelta(days=1)

        return cycle_start, cycle_end

    def calculate_cost(
        self,
        input_tokens: int,
        output_tokens: int,
        input_rate: float,
        output_rate: float,
    ) -> Decimal:
        """Calculate cost in USD from token counts and rates."""
        return Decimal(str(input_tokens * input_rate + output_tokens * output_rate))

    def get_summary_response(self, user_id: UUID, **kwargs):
        """
        Get usage summary for user's current billing cycle.
        In production, this queries the DB. For now, returns placeholder.
        Override via dependency injection in tests.
        """
        from src.schemas.usage import UsageSummaryResponse
        today = date.today()
        return UsageSummaryResponse(
            billing_cycle_start=today.replace(day=1),
            billing_cycle_end=today,
            total_requests=0,
            total_input_tokens=0,
            total_output_tokens=0,
            total_cost_usd=0.0,
            monthly_limit_usd=5.00,
            remaining_usd=5.00,
            usage_percentage=0.0,
        )

    def get_details_response(self, user_id: UUID, page: int = 1, per_page: int = 20, **kwargs):
        """
        Get paginated usage detail records for user's current billing cycle.
        In production, this queries the DB. For now, returns placeholder.
        Override via dependency injection in tests.
        """
        from src.schemas.usage import UsageDetailsResponse
        return UsageDetailsResponse(
            records=[],
            total=0,
            page=page,
            per_page=per_page,
        )


# Singleton
_service: UsageService | None = None


def get_usage_service() -> UsageService:
    """Get or create singleton UsageService instance."""
    global _service
    if _service is None:
        _service = UsageService()
    return _service
