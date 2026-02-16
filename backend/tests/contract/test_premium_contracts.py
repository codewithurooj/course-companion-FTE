"""
Contract tests for premium API schemas — validates response shapes match OpenAPI contract.
TDD RED phase: These tests must FAIL before implementation, then PASS after.
"""
from datetime import datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from src.schemas.premium import (
    AdaptivePathRequest,
    AdaptivePathResponse,
    RecommendedChapter,
    PremiumAccessDenied,
    UpgradePrompt,
    InsufficientDataError,
    CostCeilingReached,
    ServiceUnavailableError,
    FocusPreference,
)
from src.schemas.usage import (
    UsageSummaryResponse,
    UsageDetailsResponse,
    UsageDetailRecord,
)


# ─── T016: PremiumAccessDenied contract tests (US2) ─────────────────────────


class TestPremiumAccessDeniedContract:
    """Verify PremiumAccessDenied schema matches OpenAPI contract."""

    def test_required_fields(self):
        data = PremiumAccessDenied(
            error="premium_access_denied",
            detail="This feature requires a Pro subscription",
            required_tier="pro",
        )
        assert data.error == "premium_access_denied"
        assert data.detail == "This feature requires a Pro subscription"
        assert data.required_tier == "pro"

    def test_with_upgrade_prompt(self):
        data = PremiumAccessDenied(
            error="premium_access_denied",
            detail="Upgrade to access",
            required_tier="pro",
            upgrade_prompt=UpgradePrompt(
                price="$19.99/mo",
                benefits=["Adaptive Learning Path", "LLM Assessments"],
                cta_text="Upgrade to Pro",
            ),
        )
        assert data.upgrade_prompt is not None
        assert data.upgrade_prompt.price == "$19.99/mo"
        assert len(data.upgrade_prompt.benefits) == 2

    def test_renewal_required_flag(self):
        data = PremiumAccessDenied(
            error="premium_access_denied",
            detail="Subscription expired",
            required_tier="pro",
            renewal_required=True,
        )
        assert data.renewal_required is True

    def test_defaults(self):
        data = PremiumAccessDenied(
            detail="Access denied",
            required_tier="pro",
        )
        assert data.error == "premium_access_denied"
        assert data.renewal_required is False
        assert data.upgrade_prompt is None


# ─── T021: AdaptivePathRequest/Response contract tests (US1) ─────────────────


class TestAdaptivePathRequestContract:
    """Verify AdaptivePathRequest schema."""

    def test_default_focus_preference(self):
        req = AdaptivePathRequest()
        assert req.focus_preference == FocusPreference.WEAKEST_AREAS

    def test_custom_focus_preference(self):
        req = AdaptivePathRequest(focus_preference="upcoming_content")
        assert req.focus_preference == FocusPreference.UPCOMING_CONTENT

    def test_invalid_focus_preference_rejected(self):
        with pytest.raises(ValidationError):
            AdaptivePathRequest(focus_preference="invalid_value")


class TestAdaptivePathResponseContract:
    """Verify AdaptivePathResponse schema matches OpenAPI contract."""

    def test_required_fields(self):
        data = AdaptivePathResponse(
            recommended_chapters=[
                RecommendedChapter(
                    chapter_id=uuid4(),
                    chapter_title="Python Basics",
                    priority=1,
                    reason="Low quiz score indicates gaps",
                ),
            ],
            focus_areas=["variable types", "control flow"],
            estimated_study_time_minutes=45,
            reasoning="Based on your quiz results...",
            generated_at=datetime.now(),
        )
        assert len(data.recommended_chapters) == 1
        assert data.estimated_study_time_minutes == 45
        assert data.usage_warning is None

    def test_with_usage_warning(self):
        data = AdaptivePathResponse(
            recommended_chapters=[],
            focus_areas=[],
            estimated_study_time_minutes=0,
            reasoning="All mastered",
            generated_at=datetime.now(),
            usage_warning="You've used 85% of your monthly allowance",
        )
        assert data.usage_warning is not None

    def test_recommended_chapter_priority_minimum(self):
        with pytest.raises(ValidationError):
            RecommendedChapter(
                chapter_id=uuid4(),
                chapter_title="Test",
                priority=0,  # must be >= 1
                reason="Test",
            )


class TestRecommendedChapterContract:
    """Verify RecommendedChapter schema."""

    def test_all_fields(self):
        ch = RecommendedChapter(
            chapter_id=uuid4(),
            chapter_title="Advanced Python",
            priority=2,
            reason="Previous chapter scores suggest need for review",
        )
        assert ch.priority == 2
        assert ch.chapter_title == "Advanced Python"


# ─── T021: InsufficientDataError / ServiceUnavailableError (US1) ─────────────


class TestInsufficientDataErrorContract:
    """Verify InsufficientDataError schema."""

    def test_required_fields(self):
        data = InsufficientDataError(
            detail="Not enough quiz data",
            minimum_quizzes_required=2,
            quizzes_completed=0,
        )
        assert data.error == "insufficient_data"
        assert data.minimum_quizzes_required == 2
        assert data.quizzes_completed == 0

    def test_with_suggestions(self):
        data = InsufficientDataError(
            detail="Complete more quizzes",
            minimum_quizzes_required=2,
            quizzes_completed=1,
            suggestions=["Complete Chapter 1 quiz", "Complete Chapter 2 quiz"],
        )
        assert len(data.suggestions) == 2


class TestServiceUnavailableErrorContract:
    """Verify ServiceUnavailableError schema."""

    def test_required_fields(self):
        data = ServiceUnavailableError(
            detail="AI service temporarily unavailable",
        )
        assert data.error == "ai_service_unavailable"
        assert data.retry_after_seconds is None

    def test_with_retry_after(self):
        data = ServiceUnavailableError(
            detail="Try again later",
            retry_after_seconds=30,
        )
        assert data.retry_after_seconds == 30


# ─── T030: CostCeilingReached contract tests (US4) ──────────────────────────


class TestCostCeilingReachedContract:
    """Verify CostCeilingReached schema."""

    def test_required_fields(self):
        data = CostCeilingReached(
            detail="Monthly limit reached",
            reset_date="2026-03-01",
        )
        assert data.error == "cost_ceiling_reached"
        assert data.reset_date == "2026-03-01"

    def test_with_usage_details(self):
        data = CostCeilingReached(
            detail="You've reached your monthly limit",
            reset_date="2026-03-01",
            current_usage_usd=5.00,
            monthly_limit_usd=5.00,
        )
        assert data.current_usage_usd == 5.00
        assert data.monthly_limit_usd == 5.00


# ─── T037: UsageSummary/Details contract tests (US3) ─────────────────────────


class TestUsageSummaryResponseContract:
    """Verify UsageSummaryResponse schema."""

    def test_required_fields(self):
        from datetime import date
        data = UsageSummaryResponse(
            billing_cycle_start=date(2026, 2, 1),
            billing_cycle_end=date(2026, 2, 28),
            total_requests=10,
            total_input_tokens=8000,
            total_output_tokens=4000,
            total_cost_usd=0.09,
            monthly_limit_usd=5.00,
            remaining_usd=4.91,
            usage_percentage=1.8,
        )
        assert data.total_requests == 10
        assert data.remaining_usd == 4.91
        assert data.usage_percentage == 1.8

    def test_zero_usage(self):
        from datetime import date
        data = UsageSummaryResponse(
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
        assert data.total_requests == 0
        assert data.remaining_usd == 5.00


class TestUsageDetailsResponseContract:
    """Verify UsageDetailsResponse schema."""

    def test_paginated_response(self):
        data = UsageDetailsResponse(
            records=[
                UsageDetailRecord(
                    id=uuid4(),
                    feature="adaptive_path",
                    input_tokens=800,
                    output_tokens=400,
                    cost_usd=0.009,
                    model_id="claude-sonnet",
                    created_at=datetime.now(),
                ),
            ],
            total=1,
            page=1,
            per_page=20,
        )
        assert len(data.records) == 1
        assert data.total == 1
        assert data.page == 1

    def test_empty_records(self):
        data = UsageDetailsResponse(
            records=[],
            total=0,
            page=1,
            per_page=20,
        )
        assert len(data.records) == 0
