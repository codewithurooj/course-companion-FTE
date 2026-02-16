"""
Unit tests for assessment service — business logic tests.
"""
import json
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from src.models.user import SubscriptionTier
from src.services.assessment_service import (
    build_assessment_prompt,
    parse_llm_response,
    compute_question_hash,
    check_assessment_access,
    check_rate_limit,
    get_tier_daily_limit,
    generate_fallback_evaluation,
    calculate_estimated_cost,
    DAILY_LIMIT_PRO,
    DAILY_LIMIT_TEAM,
)


# ─── US1: build_assessment_prompt ────────────────────────────────────────────


class TestBuildAssessmentPrompt:
    """T026: build_assessment_prompt constructs correct system prompt and user message."""

    def test_returns_tuple_of_two_strings(self):
        system, user = build_assessment_prompt("Q?", "Rubric", 10, "My answer")
        assert isinstance(system, str)
        assert isinstance(user, str)

    def test_system_prompt_contains_grader_role(self):
        system, _ = build_assessment_prompt("Q?", "Rubric", 10, "My answer")
        assert "assessment grader" in system.lower()

    def test_system_prompt_contains_max_points(self):
        system, _ = build_assessment_prompt("Q?", "Rubric", 25, "My answer")
        assert "25" in system

    def test_system_prompt_requests_json(self):
        system, _ = build_assessment_prompt("Q?", "Rubric", 10, "My answer")
        assert "json" in system.lower()

    def test_user_message_contains_all_fields(self):
        _, user = build_assessment_prompt(
            "What is recursion?", "Explain clearly", 10, "It calls itself"
        )
        assert "What is recursion?" in user
        assert "Explain clearly" in user
        assert "10" in user
        assert "It calls itself" in user


# ─── US1: parse_llm_response ─────────────────────────────────────────────────


class TestParseLLMResponse:
    """T027: parse_llm_response parses valid JSON and clamps score."""

    def test_parses_valid_json(self):
        raw = json.dumps({
            "score": 7,
            "feedback": "Good work.",
            "strengths": ["Clear"],
            "areas_to_improve": ["More detail"],
            "model_answer": "Ideal answer.",
        })
        result = parse_llm_response(raw, 10)
        assert result["score"] == 7
        assert result["feedback"] == "Good work."

    def test_clamps_score_above_max(self):
        raw = json.dumps({
            "score": 15,
            "feedback": "Over-generous.",
            "strengths": [],
            "areas_to_improve": [],
            "model_answer": "Answer.",
        })
        result = parse_llm_response(raw, 10)
        assert result["score"] == 10

    def test_clamps_score_below_zero(self):
        raw = json.dumps({
            "score": -5,
            "feedback": "Harsh.",
            "strengths": [],
            "areas_to_improve": [],
            "model_answer": "Answer.",
        })
        result = parse_llm_response(raw, 10)
        assert result["score"] == 0

    def test_clamps_float_score(self):
        raw = json.dumps({
            "score": 7.8,
            "feedback": "Good.",
            "strengths": [],
            "areas_to_improve": [],
            "model_answer": "Answer.",
        })
        result = parse_llm_response(raw, 10)
        assert result["score"] == 7

    def test_raises_on_invalid_json(self):
        with pytest.raises(ValueError, match="Failed to parse"):
            parse_llm_response("not json at all", 10)

    def test_raises_on_missing_fields(self):
        raw = json.dumps({"score": 5, "feedback": "Ok."})
        with pytest.raises(ValueError, match="missing required fields"):
            parse_llm_response(raw, 10)

    def test_raises_on_non_numeric_score(self):
        raw = json.dumps({
            "score": "seven",
            "feedback": "Ok.",
            "strengths": [],
            "areas_to_improve": [],
            "model_answer": "Answer.",
        })
        with pytest.raises(ValueError, match="Score must be numeric"):
            parse_llm_response(raw, 10)


# ─── US1: compute_question_hash ──────────────────────────────────────────────


class TestComputeQuestionHash:
    """T028: compute_question_hash returns 64-char hex SHA-256."""

    def test_returns_64_char_hex(self):
        h = compute_question_hash("What is recursion?")
        assert len(h) == 64
        assert all(c in "0123456789abcdef" for c in h)

    def test_same_input_same_hash(self):
        h1 = compute_question_hash("What is recursion?")
        h2 = compute_question_hash("What is recursion?")
        assert h1 == h2

    def test_different_input_different_hash(self):
        h1 = compute_question_hash("What is recursion?")
        h2 = compute_question_hash("What is iteration?")
        assert h1 != h2


# ─── US2: check_assessment_access ────────────────────────────────────────────


class TestCheckAssessmentAccess:
    """Unit tests for tier-checking logic."""

    def test_pro_user_passes(self):
        user = MagicMock()
        user.subscription_tier = SubscriptionTier.PRO
        check_assessment_access(user)  # Should not raise

    def test_team_user_passes(self):
        user = MagicMock()
        user.subscription_tier = SubscriptionTier.TEAM
        check_assessment_access(user)  # Should not raise

    def test_free_user_raises_403(self):
        from fastapi import HTTPException
        user = MagicMock()
        user.subscription_tier = SubscriptionTier.FREE
        with pytest.raises(HTTPException) as exc_info:
            check_assessment_access(user)
        assert exc_info.value.status_code == 403

    def test_premium_user_raises_403(self):
        from fastapi import HTTPException
        user = MagicMock()
        user.subscription_tier = SubscriptionTier.PREMIUM
        with pytest.raises(HTTPException) as exc_info:
            check_assessment_access(user)
        assert exc_info.value.status_code == 403


# ─── US3: Rate Limiting ──────────────────────────────────────────────────────


class TestGetTierDailyLimit:
    """T042: get_tier_daily_limit returns correct limits."""

    def test_pro_limit_is_10(self):
        assert get_tier_daily_limit(SubscriptionTier.PRO) == 10

    def test_team_limit_is_20(self):
        assert get_tier_daily_limit(SubscriptionTier.TEAM) == 20


class TestCheckRateLimit:
    """T041: check_rate_limit returns remaining or raises 429."""

    def test_under_limit_returns_remaining(self):
        user = MagicMock()
        user.subscription_tier = SubscriptionTier.PRO
        remaining = check_rate_limit(user, 5)
        assert remaining == 5  # 10 - 5

    def test_at_limit_raises_429(self):
        from fastapi import HTTPException
        user = MagicMock()
        user.subscription_tier = SubscriptionTier.PRO
        with pytest.raises(HTTPException) as exc_info:
            check_rate_limit(user, 10)
        assert exc_info.value.status_code == 429

    def test_over_limit_raises_429(self):
        from fastapi import HTTPException
        user = MagicMock()
        user.subscription_tier = SubscriptionTier.PRO
        with pytest.raises(HTTPException) as exc_info:
            check_rate_limit(user, 15)
        assert exc_info.value.status_code == 429

    def test_team_at_limit_raises_429(self):
        from fastapi import HTTPException
        user = MagicMock()
        user.subscription_tier = SubscriptionTier.TEAM
        with pytest.raises(HTTPException) as exc_info:
            check_rate_limit(user, 20)
        assert exc_info.value.status_code == 429

    def test_429_includes_reset_time(self):
        from fastapi import HTTPException
        user = MagicMock()
        user.subscription_tier = SubscriptionTier.PRO
        with pytest.raises(HTTPException) as exc_info:
            check_rate_limit(user, 10)
        detail = exc_info.value.detail
        assert "resets_at" in detail["error"]["details"]


# ─── US4: Fallback Evaluation ────────────────────────────────────────────────


class TestGenerateFallbackEvaluation:
    """T050: generate_fallback_evaluation returns correct fallback result."""

    def test_returns_rule_based_fallback_method(self):
        result = generate_fallback_evaluation("Some answer text", 10)
        assert result["evaluation_method"] == "rule-based-fallback"

    def test_returns_score_within_range(self):
        result = generate_fallback_evaluation("Some answer text", 10)
        assert 0 <= result["score"] <= 10

    def test_returns_fallback_feedback_text(self):
        result = generate_fallback_evaluation("Some answer text", 10)
        assert "simplified method" in result["feedback"]
        assert "resubmit" in result["feedback"].lower()

    def test_returns_strengths_and_areas(self):
        result = generate_fallback_evaluation("Some answer text", 10)
        assert isinstance(result["strengths"], list)
        assert isinstance(result["areas_to_improve"], list)
        assert len(result["strengths"]) >= 1
        assert len(result["areas_to_improve"]) >= 1

    def test_short_answer_gets_lower_score(self):
        short = generate_fallback_evaluation("Hi", 10)
        long = generate_fallback_evaluation("x" * 500, 10)
        assert short["score"] <= long["score"]

    def test_malformed_json_triggers_fallback_path(self):
        """T051: parse_llm_response with malformed JSON triggers ValueError."""
        with pytest.raises(ValueError):
            parse_llm_response("{malformed json", 10)


# ─── US5: Cost Calculation ───────────────────────────────────────────────────


class TestCalculateEstimatedCost:
    """T057: Cost calculated as (input_tokens * 3 + output_tokens * 15) / 1_000_000."""

    def test_typical_assessment_cost(self):
        cost = calculate_estimated_cost(800, 700)
        # (800 * 3 + 700 * 15) / 1_000_000 = (2400 + 10500) / 1_000_000 = 0.0129
        expected = Decimal("0.012900")
        assert cost == expected

    def test_zero_tokens_zero_cost(self):
        cost = calculate_estimated_cost(0, 0)
        assert cost == Decimal("0")

    def test_fallback_zero_cost(self):
        """T058: Fallback with zero tokens produces zero cost."""
        cost = calculate_estimated_cost(0, 0)
        assert cost == Decimal("0")
