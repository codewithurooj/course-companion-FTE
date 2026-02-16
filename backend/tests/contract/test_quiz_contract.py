"""
Contract tests for quiz API schemas — validates response shapes match OpenAPI contract.
TDD RED phase: These tests must FAIL before implementation.
"""
from datetime import datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from src.schemas.quiz import (
    QuestionOptionResponse,
    QuestionResponse,
    QuizResponse,
    QuizSubmission,
    QuestionFeedback,
    QuizResult,
    AttemptSummary,
    AttemptHistoryResponse,
)


# ─── T012: QuizResponse contract tests ──────────────────────────────────────

class TestQuizResponseContract:
    """Verify QuizResponse schema matches OpenAPI contract."""

    def test_quiz_response_required_fields(self):
        data = QuizResponse(
            id=uuid4(),
            chapter_id=uuid4(),
            title="Python Basics Quiz",
            passing_score=70,
            question_count=3,
            questions=[
                QuestionResponse(
                    id="q1",
                    question_type="multiple_choice",
                    prompt="What keyword defines a function?",
                    options=[
                        QuestionOptionResponse(id="a", text="function"),
                        QuestionOptionResponse(id="b", text="def"),
                    ],
                ),
            ],
        )
        assert data.title == "Python Basics Quiz"
        assert data.passing_score == 70
        assert data.question_count == 3
        assert len(data.questions) == 1

    def test_question_response_excludes_correct_answer(self):
        """QuestionResponse must NOT have correct_answer or explanation."""
        q = QuestionResponse(
            id="q1",
            question_type="multiple_choice",
            prompt="Test?",
            options=[QuestionOptionResponse(id="a", text="A")],
        )
        assert not hasattr(q, "correct_answer")
        assert not hasattr(q, "explanation")

    def test_question_response_options_nullable(self):
        """True/false and fill_in_blank have no options."""
        q = QuestionResponse(
            id="q2",
            question_type="true_false",
            prompt="Python is statically typed.",
            options=None,
        )
        assert q.options is None


class TestQuizSubmissionContract:
    """Verify QuizSubmission schema."""

    def test_accepts_string_and_bool_answers(self):
        sub = QuizSubmission(answers={"q1": "b", "q2": True, "q3": "print"})
        assert sub.answers["q1"] == "b"
        assert sub.answers["q2"] is True

    def test_accepts_empty_answers(self):
        sub = QuizSubmission(answers={})
        assert sub.answers == {}


class TestQuizResultContract:
    """Verify QuizResult schema matches OpenAPI contract."""

    def test_quiz_result_required_fields(self):
        result = QuizResult(
            attempt_id=uuid4(),
            quiz_id=uuid4(),
            score=100,
            passed=True,
            passing_score=70,
            total_questions=3,
            correct_count=3,
            per_question_feedback=[
                QuestionFeedback(
                    question_id="q1",
                    submitted_answer="b",
                    correct_answer="b",
                    is_correct=True,
                    explanation="def defines functions.",
                ),
            ],
        )
        assert result.score == 100
        assert result.passed is True
        assert len(result.per_question_feedback) == 1

    def test_question_feedback_includes_all_fields(self):
        fb = QuestionFeedback(
            question_id="q1",
            submitted_answer="b",
            correct_answer="b",
            is_correct=True,
            explanation="Correct!",
        )
        assert fb.question_id == "q1"
        assert fb.submitted_answer == "b"
        assert fb.correct_answer == "b"
        assert fb.is_correct is True
        assert fb.explanation == "Correct!"

    def test_feedback_nullable_submitted_answer(self):
        fb = QuestionFeedback(
            question_id="q1",
            submitted_answer=None,
            correct_answer="b",
            is_correct=False,
            explanation="Missing answer.",
        )
        assert fb.submitted_answer is None


# ─── T020: AttemptHistory contract tests ─────────────────────────────────────

class TestAttemptHistoryContract:
    """Verify AttemptSummary and AttemptHistoryResponse schemas."""

    def test_attempt_summary_required_fields(self):
        summary = AttemptSummary(
            id=uuid4(),
            quiz_id=uuid4(),
            score=85,
            passed=True,
            created_at=datetime.now(),
        )
        assert summary.score == 85
        assert summary.passed is True

    def test_attempt_history_response(self):
        qid = uuid4()
        resp = AttemptHistoryResponse(
            quiz_id=qid,
            quiz_title="Python Basics Quiz",
            passing_score=70,
            attempts=[
                AttemptSummary(
                    id=uuid4(),
                    quiz_id=qid,
                    score=100,
                    passed=True,
                    created_at=datetime.now(),
                ),
            ],
            best_score=100,
            attempt_count=1,
        )
        assert resp.attempt_count == 1
        assert resp.best_score == 100

    def test_attempt_history_nullable_best_score(self):
        resp = AttemptHistoryResponse(
            quiz_id=uuid4(),
            quiz_title="Quiz",
            passing_score=70,
            attempts=[],
            best_score=None,
            attempt_count=0,
        )
        assert resp.best_score is None
        assert resp.attempt_count == 0
