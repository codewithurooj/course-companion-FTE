"""
Quiz grading service — pure functions for deterministic quiz grading.

All grading is rule-based with exact matching. Zero LLM calls.
"""
from __future__ import annotations


def grade_answer(question: dict, answer: str | bool | None) -> bool:
    """Grade a single answer against the correct answer.

    Args:
        question: Question dict with question_type and correct_answer.
        answer: Student's submitted answer (or None if missing).

    Returns:
        True if correct, False otherwise.
    """
    if answer is None:
        return False

    question_type = question.get("question_type")
    correct = question.get("correct_answer")

    if question_type == "multiple_choice":
        return str(answer).strip().lower() == str(correct).strip().lower()

    elif question_type == "true_false":
        # Handle both boolean and string inputs
        if isinstance(answer, bool):
            answer_bool = answer
        elif isinstance(answer, str):
            answer_bool = answer.strip().lower() == "true"
        else:
            return False

        if isinstance(correct, bool):
            correct_bool = correct
        elif isinstance(correct, str):
            correct_bool = correct.strip().lower() == "true"
        else:
            return False

        return answer_bool == correct_bool

    elif question_type == "fill_in_blank":
        return str(answer).strip().lower() == str(correct).strip().lower()

    # Unknown question type
    return False


def grade_quiz(
    questions: list[dict],
    answers: dict[str, str | bool],
    passing_score: int,
) -> dict:
    """Grade a full quiz submission.

    Args:
        questions: List of question dicts from the quiz.
        answers: Map of question_id -> submitted answer.
        passing_score: Minimum percentage to pass (0-100).

    Returns:
        Dict with score, passed, correct_count, total_questions, feedback.
    """
    total = len(questions)
    correct_count = 0
    feedback = []

    for q in questions:
        qid = q["id"]
        submitted = answers.get(qid)
        is_correct = grade_answer(q, submitted)
        if is_correct:
            correct_count += 1

        feedback.append({
            "question_id": qid,
            "submitted_answer": submitted,
            "correct_answer": q["correct_answer"],
            "is_correct": is_correct,
            "explanation": q.get("explanation", ""),
        })

    score = round(correct_count / total * 100) if total > 0 else 0

    return {
        "score": score,
        "passed": score >= passing_score,
        "correct_count": correct_count,
        "total_questions": total,
        "feedback": feedback,
    }


def validate_submission_questions(
    submission: dict[str, str | bool],
    valid_ids: set[str],
) -> list[str]:
    """Return list of question IDs in submission that are not valid.

    Args:
        submission: Map of question_id -> answer.
        valid_ids: Set of valid question IDs from the quiz.

    Returns:
        Sorted list of invalid question IDs.
    """
    invalid = [qid for qid in submission if qid not in valid_ids]
    return sorted(invalid)
