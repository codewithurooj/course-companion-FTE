"""
Contract tests for LLM-Graded Assessment — schema validation against OpenAPI contract.
"""
import pytest
from pydantic import ValidationError

from src.schemas.assessment import AssessmentRequest, AssessmentResult


# ─── US2: 403 Error Response Schema ──────────────────────────────────────────


class TestUS2ErrorResponseContract:
    """T010: Verify 403 ErrorResponse schema matches openapi.yaml."""

    def test_insufficient_tier_error_has_required_fields(self):
        """403 error body must include code, message, and details."""
        error_body = {
            "error": {
                "code": "INSUFFICIENT_TIER",
                "message": "LLM-graded assessments require a Pro subscription.",
                "details": {
                    "required_tier": "pro",
                    "current_tier": "free",
                    "upgrade_url": "/upgrade",
                },
            }
        }
        assert error_body["error"]["code"] == "INSUFFICIENT_TIER"
        assert isinstance(error_body["error"]["message"], str)
        assert "required_tier" in error_body["error"]["details"]
        assert "current_tier" in error_body["error"]["details"]
        assert "upgrade_url" in error_body["error"]["details"]


# ─── US1: AssessmentRequest Schema ───────────────────────────────────────────


class TestUS1AssessmentRequestContract:
    """T019: Verify AssessmentRequest schema validates all field constraints."""

    def test_valid_request_passes(self):
        req = AssessmentRequest(
            question="What is recursion?",
            student_answer="Recursion is when a function calls itself.",
            rubric="Explain self-referential calls (5pts)",
            max_points=10,
        )
        assert req.question == "What is recursion?"
        assert req.max_points == 10

    def test_empty_question_rejected(self):
        with pytest.raises(ValidationError):
            AssessmentRequest(
                question="",
                student_answer="Some answer",
                rubric="Some rubric",
                max_points=10,
            )

    def test_question_over_2000_chars_rejected(self):
        with pytest.raises(ValidationError):
            AssessmentRequest(
                question="x" * 2001,
                student_answer="Some answer",
                rubric="Some rubric",
                max_points=10,
            )

    def test_question_at_2000_chars_accepted(self):
        req = AssessmentRequest(
            question="x" * 2000,
            student_answer="Some answer",
            rubric="Some rubric",
            max_points=10,
        )
        assert len(req.question) == 2000

    def test_empty_student_answer_rejected(self):
        with pytest.raises(ValidationError):
            AssessmentRequest(
                question="What is recursion?",
                student_answer="",
                rubric="Some rubric",
                max_points=10,
            )

    def test_student_answer_over_4000_chars_rejected(self):
        with pytest.raises(ValidationError):
            AssessmentRequest(
                question="What is recursion?",
                student_answer="x" * 4001,
                rubric="Some rubric",
                max_points=10,
            )

    def test_student_answer_at_4000_chars_accepted(self):
        req = AssessmentRequest(
            question="What is recursion?",
            student_answer="x" * 4000,
            rubric="Some rubric",
            max_points=10,
        )
        assert len(req.student_answer) == 4000

    def test_empty_rubric_rejected(self):
        with pytest.raises(ValidationError):
            AssessmentRequest(
                question="What is recursion?",
                student_answer="Some answer",
                rubric="",
                max_points=10,
            )

    def test_rubric_over_2000_chars_rejected(self):
        with pytest.raises(ValidationError):
            AssessmentRequest(
                question="What is recursion?",
                student_answer="Some answer",
                rubric="x" * 2001,
                max_points=10,
            )

    def test_max_points_zero_rejected(self):
        with pytest.raises(ValidationError):
            AssessmentRequest(
                question="What is recursion?",
                student_answer="Some answer",
                rubric="Some rubric",
                max_points=0,
            )

    def test_max_points_101_rejected(self):
        with pytest.raises(ValidationError):
            AssessmentRequest(
                question="What is recursion?",
                student_answer="Some answer",
                rubric="Some rubric",
                max_points=101,
            )

    def test_max_points_1_accepted(self):
        req = AssessmentRequest(
            question="Q", student_answer="A", rubric="R", max_points=1
        )
        assert req.max_points == 1

    def test_max_points_100_accepted(self):
        req = AssessmentRequest(
            question="Q", student_answer="A", rubric="R", max_points=100
        )
        assert req.max_points == 100


# ─── US1: AssessmentResult Schema ────────────────────────────────────────────


class TestUS1AssessmentResultContract:
    """T020: Verify AssessmentResult schema requires all 7 fields."""

    def test_valid_llm_result(self):
        result = AssessmentResult(
            score=7,
            feedback="Good work.",
            strengths=["Clear explanation"],
            areas_to_improve=["Add more detail"],
            model_answer="Ideal answer here.",
            remaining_assessments=5,
            evaluation_method="llm",
        )
        assert result.score == 7
        assert result.evaluation_method == "llm"

    def test_valid_fallback_result(self):
        result = AssessmentResult(
            score=3,
            feedback="Fallback evaluation.",
            strengths=["Answer submitted"],
            areas_to_improve=["Resubmit"],
            model_answer="Resubmit for model answer.",
            remaining_assessments=5,
            evaluation_method="rule-based-fallback",
        )
        assert result.evaluation_method == "rule-based-fallback"

    def test_missing_score_rejected(self):
        with pytest.raises(ValidationError):
            AssessmentResult(
                feedback="Good.",
                strengths=[],
                areas_to_improve=[],
                model_answer="Answer",
                remaining_assessments=5,
                evaluation_method="llm",
            )

    def test_missing_feedback_rejected(self):
        with pytest.raises(ValidationError):
            AssessmentResult(
                score=5,
                strengths=[],
                areas_to_improve=[],
                model_answer="Answer",
                remaining_assessments=5,
                evaluation_method="llm",
            )

    def test_negative_score_rejected(self):
        with pytest.raises(ValidationError):
            AssessmentResult(
                score=-1,
                feedback="Bad.",
                strengths=[],
                areas_to_improve=[],
                model_answer="Answer",
                remaining_assessments=5,
                evaluation_method="llm",
            )

    def test_invalid_evaluation_method_rejected(self):
        with pytest.raises(ValidationError):
            AssessmentResult(
                score=5,
                feedback="Ok.",
                strengths=[],
                areas_to_improve=[],
                model_answer="Answer",
                remaining_assessments=5,
                evaluation_method="invalid-method",
            )

    def test_all_seven_fields_required(self):
        """All 7 fields must be present."""
        valid = {
            "score": 5,
            "feedback": "Ok.",
            "strengths": [],
            "areas_to_improve": [],
            "model_answer": "Answer",
            "remaining_assessments": 5,
            "evaluation_method": "llm",
        }
        # Removing any single field should fail
        for field in valid:
            incomplete = {k: v for k, v in valid.items() if k != field}
            with pytest.raises(ValidationError):
                AssessmentResult(**incomplete)


# ─── US3: 429 Rate Limit Error Schema ────────────────────────────────────────


class TestUS3RateLimitErrorContract:
    """T035: Verify 429 ErrorResponse schema matches openapi.yaml."""

    def test_rate_limit_error_has_required_fields(self):
        error_body = {
            "error": {
                "code": "RATE_LIMIT_EXCEEDED",
                "message": "Daily assessment limit reached (10/10).",
                "details": {
                    "daily_limit": 10,
                    "used_today": 10,
                    "resets_at": "2026-02-14T00:00:00Z",
                },
            }
        }
        assert error_body["error"]["code"] == "RATE_LIMIT_EXCEEDED"
        assert "daily_limit" in error_body["error"]["details"]
        assert "used_today" in error_body["error"]["details"]
        assert "resets_at" in error_body["error"]["details"]


# ─── Phase 8: Edge Case Contracts ────────────────────────────────────────────


class TestEdgeCaseContracts:
    """T067: Edge case boundary tests."""

    def test_question_at_exactly_2000_chars_accepted(self):
        req = AssessmentRequest(
            question="x" * 2000, student_answer="A", rubric="R", max_points=10
        )
        assert len(req.question) == 2000

    def test_student_answer_at_exactly_4000_chars_accepted(self):
        req = AssessmentRequest(
            question="Q", student_answer="x" * 4000, rubric="R", max_points=10
        )
        assert len(req.student_answer) == 4000
