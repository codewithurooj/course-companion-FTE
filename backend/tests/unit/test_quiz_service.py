"""
Unit tests for quiz grading service — pure function tests.
TDD RED phase: These tests must FAIL before implementation.
"""
import pytest


# ─── T006: grade_answer tests ───────────────────────────────────────────────

class TestGradeAnswer:
    """Test grade_answer() for all question types."""

    def test_multiple_choice_correct(self):
        from src.services.quiz_service import grade_answer
        question = {
            "id": "q1",
            "question_type": "multiple_choice",
            "correct_answer": "b",
        }
        assert grade_answer(question, "b") is True

    def test_multiple_choice_incorrect(self):
        from src.services.quiz_service import grade_answer
        question = {
            "id": "q1",
            "question_type": "multiple_choice",
            "correct_answer": "b",
        }
        assert grade_answer(question, "a") is False

    def test_multiple_choice_case_insensitive(self):
        from src.services.quiz_service import grade_answer
        question = {
            "id": "q1",
            "question_type": "multiple_choice",
            "correct_answer": "b",
        }
        assert grade_answer(question, "B") is True

    def test_true_false_correct_bool(self):
        from src.services.quiz_service import grade_answer
        question = {
            "id": "q2",
            "question_type": "true_false",
            "correct_answer": False,
        }
        assert grade_answer(question, False) is True

    def test_true_false_correct_string(self):
        from src.services.quiz_service import grade_answer
        question = {
            "id": "q2",
            "question_type": "true_false",
            "correct_answer": False,
        }
        assert grade_answer(question, "false") is True

    def test_true_false_incorrect(self):
        from src.services.quiz_service import grade_answer
        question = {
            "id": "q2",
            "question_type": "true_false",
            "correct_answer": False,
        }
        assert grade_answer(question, True) is False

    def test_fill_in_blank_exact(self):
        from src.services.quiz_service import grade_answer
        question = {
            "id": "q3",
            "question_type": "fill_in_blank",
            "correct_answer": "print",
        }
        assert grade_answer(question, "print") is True

    def test_fill_in_blank_case_insensitive(self):
        from src.services.quiz_service import grade_answer
        question = {
            "id": "q3",
            "question_type": "fill_in_blank",
            "correct_answer": "print",
        }
        assert grade_answer(question, "PRINT") is True

    def test_fill_in_blank_whitespace_trimmed(self):
        from src.services.quiz_service import grade_answer
        question = {
            "id": "q3",
            "question_type": "fill_in_blank",
            "correct_answer": "print",
        }
        assert grade_answer(question, "  PRINT  ") is True

    def test_none_answer_returns_false(self):
        from src.services.quiz_service import grade_answer
        question = {
            "id": "q1",
            "question_type": "multiple_choice",
            "correct_answer": "b",
        }
        assert grade_answer(question, None) is False

    def test_unknown_question_type_returns_false(self):
        from src.services.quiz_service import grade_answer
        question = {
            "id": "q1",
            "question_type": "unknown_type",
            "correct_answer": "b",
        }
        assert grade_answer(question, "b") is False


# ─── T007: grade_quiz tests ─────────────────────────────────────────────────

SAMPLE_QUESTIONS = [
    {
        "id": "q1",
        "question_type": "multiple_choice",
        "prompt": "What keyword defines a function?",
        "options": [{"id": "a", "text": "function"}, {"id": "b", "text": "def"}],
        "correct_answer": "b",
        "explanation": "def defines functions.",
    },
    {
        "id": "q2",
        "question_type": "true_false",
        "prompt": "Python is statically typed.",
        "correct_answer": False,
        "explanation": "Python is dynamically typed.",
    },
    {
        "id": "q3",
        "question_type": "fill_in_blank",
        "prompt": "Use _____ to print output.",
        "correct_answer": "print",
        "explanation": "print() outputs to console.",
    },
]


class TestGradeQuiz:
    """Test grade_quiz() for full quiz grading."""

    def test_perfect_score(self):
        from src.services.quiz_service import grade_quiz
        answers = {"q1": "b", "q2": False, "q3": "print"}
        result = grade_quiz(SAMPLE_QUESTIONS, answers, passing_score=70)
        assert result["score"] == 100
        assert result["passed"] is True
        assert result["correct_count"] == 3
        assert result["total_questions"] == 3

    def test_failing_score(self):
        from src.services.quiz_service import grade_quiz
        answers = {"q1": "a", "q2": True, "q3": "wrong"}
        result = grade_quiz(SAMPLE_QUESTIONS, answers, passing_score=70)
        assert result["score"] == 0
        assert result["passed"] is False
        assert result["correct_count"] == 0

    def test_partial_score_with_rounding(self):
        from src.services.quiz_service import grade_quiz
        # 1 out of 3 correct = 33%
        answers = {"q1": "b", "q2": True, "q3": "wrong"}
        result = grade_quiz(SAMPLE_QUESTIONS, answers, passing_score=70)
        assert result["score"] == 33
        assert result["passed"] is False
        assert result["correct_count"] == 1

    def test_missing_answers_graded_as_incorrect(self):
        from src.services.quiz_service import grade_quiz
        # Only answer q1
        answers = {"q1": "b"}
        result = grade_quiz(SAMPLE_QUESTIONS, answers, passing_score=70)
        assert result["score"] == 33
        assert result["correct_count"] == 1

    def test_empty_submission_all_wrong(self):
        from src.services.quiz_service import grade_quiz
        answers = {}
        result = grade_quiz(SAMPLE_QUESTIONS, answers, passing_score=70)
        assert result["score"] == 0
        assert result["passed"] is False
        assert result["correct_count"] == 0

    def test_custom_passing_score(self):
        from src.services.quiz_service import grade_quiz
        # 2 out of 3 correct = 67%, passing is 60
        answers = {"q1": "b", "q2": False, "q3": "wrong"}
        result = grade_quiz(SAMPLE_QUESTIONS, answers, passing_score=60)
        assert result["score"] == 67
        assert result["passed"] is True

    def test_feedback_array_returned(self):
        from src.services.quiz_service import grade_quiz
        answers = {"q1": "b", "q2": True, "q3": "print"}
        result = grade_quiz(SAMPLE_QUESTIONS, answers, passing_score=70)
        assert len(result["feedback"]) == 3
        # Check first feedback item
        fb = result["feedback"][0]
        assert fb["question_id"] == "q1"
        assert fb["is_correct"] is True
        assert fb["submitted_answer"] == "b"
        assert fb["correct_answer"] == "b"
        assert fb["explanation"] == "def defines functions."


# ─── T008: validate_submission_questions tests ───────────────────────────────

class TestValidateSubmissionQuestions:
    """Test validate_submission_questions()."""

    def test_all_valid_ids_returns_empty(self):
        from src.services.quiz_service import validate_submission_questions
        valid_ids = {"q1", "q2", "q3"}
        submission = {"q1": "a", "q2": True, "q3": "answer"}
        assert validate_submission_questions(submission, valid_ids) == []

    def test_invalid_ids_returned(self):
        from src.services.quiz_service import validate_submission_questions
        valid_ids = {"q1", "q2", "q3"}
        submission = {"q1": "a", "q99": "x"}
        result = validate_submission_questions(submission, valid_ids)
        assert result == ["q99"]

    def test_mix_of_valid_and_invalid(self):
        from src.services.quiz_service import validate_submission_questions
        valid_ids = {"q1", "q2", "q3"}
        submission = {"q1": "a", "q99": "x", "q100": "y"}
        result = validate_submission_questions(submission, valid_ids)
        assert sorted(result) == ["q100", "q99"]

    def test_empty_submission_returns_empty(self):
        from src.services.quiz_service import validate_submission_questions
        valid_ids = {"q1", "q2", "q3"}
        submission = {}
        assert validate_submission_questions(submission, valid_ids) == []


# ─── T026: Edge case unit tests ─────────────────────────────────────────────

class TestGradeQuizEdgeCases:
    """Edge case tests for quiz grading."""

    def test_quiz_with_zero_questions_returns_zero(self):
        from src.services.quiz_service import grade_quiz
        result = grade_quiz([], {}, passing_score=70)
        assert result["score"] == 0
        assert result["total_questions"] == 0
        assert result["correct_count"] == 0

    def test_rounding_one_third(self):
        from src.services.quiz_service import grade_quiz
        # 1 out of 3 = 33.33... -> 33
        result = grade_quiz(SAMPLE_QUESTIONS, {"q1": "b"}, passing_score=70)
        assert result["score"] == 33

    def test_rounding_two_thirds(self):
        from src.services.quiz_service import grade_quiz
        # 2 out of 3 = 66.66... -> 67
        result = grade_quiz(
            SAMPLE_QUESTIONS,
            {"q1": "b", "q2": False, "q3": "wrong"},
            passing_score=70,
        )
        assert result["score"] == 67

    def test_large_quiz_performance(self):
        """Grading 50 questions should complete quickly."""
        from src.services.quiz_service import grade_quiz
        import time

        questions = [
            {
                "id": f"q{i}",
                "question_type": "multiple_choice",
                "correct_answer": "a",
                "explanation": f"Explanation {i}",
            }
            for i in range(50)
        ]
        answers = {f"q{i}": "a" for i in range(50)}

        start = time.monotonic()
        result = grade_quiz(questions, answers, passing_score=70)
        elapsed = time.monotonic() - start

        assert result["score"] == 100
        assert result["total_questions"] == 50
        assert elapsed < 0.5  # Should be well under 500ms
