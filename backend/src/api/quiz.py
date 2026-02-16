"""
Quiz API endpoints.
GET  /chapters/{chapter_id}/quiz                    - Get quiz for a chapter (answers hidden)
POST /quizzes/{quiz_id}/submit                      - Submit quiz for grading
GET  /users/{user_id}/quizzes/{quiz_id}/attempts    - Get attempt history
"""
from __future__ import annotations

from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db
from src.models.chapter import Chapter
from src.models.quiz import Quiz
from src.models.quiz_attempt import QuizAttempt
from src.schemas.quiz import (
    AttemptHistoryResponse,
    AttemptSummary,
    QuestionFeedback,
    QuestionOptionResponse,
    QuestionResponse,
    QuizResponse,
    QuizResult,
    QuizSubmission,
)
from src.services.quiz_service import grade_quiz, validate_submission_questions

router = APIRouter(tags=["Quiz"])


def _quiz_to_response(quiz: Quiz) -> QuizResponse:
    """Convert Quiz model to QuizResponse, stripping answers and explanations."""
    questions = []
    for q in quiz.questions:
        options = None
        if q.get("options"):
            options = [
                QuestionOptionResponse(id=opt["id"], text=opt["text"])
                for opt in q["options"]
            ]
        questions.append(
            QuestionResponse(
                id=q["id"],
                question_type=q["question_type"],
                prompt=q["prompt"],
                options=options,
            )
        )
    return QuizResponse(
        id=quiz.id,
        chapter_id=quiz.chapter_id,
        title=quiz.title,
        passing_score=quiz.passing_score,
        question_count=len(quiz.questions),
        questions=questions,
    )


# --- US1: Get Quiz for Chapter ---


@router.get(
    "/chapters/{chapter_id}/quiz",
    response_model=QuizResponse,
    responses={
        404: {"description": "Chapter or quiz not found"},
    },
)
async def get_chapter_quiz(
    chapter_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Retrieve quiz for a chapter with answers hidden."""
    # Check chapter exists
    result = await db.execute(
        select(Chapter).where(Chapter.id == chapter_id)
    )
    chapter = result.scalar_one_or_none()
    if chapter is None:
        return JSONResponse(
            status_code=404,
            content={
                "error": "chapter_not_found",
                "message": f"Chapter with ID '{chapter_id}' does not exist",
            },
        )

    # Get quiz for chapter
    result = await db.execute(
        select(Quiz).where(Quiz.chapter_id == chapter_id)
    )
    quiz = result.scalar_one_or_none()
    if quiz is None:
        return JSONResponse(
            status_code=404,
            content={
                "error": "no_quiz_for_chapter",
                "message": f"No quiz exists for chapter '{chapter_id}'",
            },
        )

    return _quiz_to_response(quiz)


# --- US1: Submit Quiz for Grading ---


@router.post(
    "/quizzes/{quiz_id}/submit",
    response_model=QuizResult,
    responses={
        400: {"description": "Invalid submission"},
        404: {"description": "Quiz not found"},
    },
)
async def submit_quiz(
    quiz_id: UUID,
    submission: QuizSubmission,
    db: AsyncSession = Depends(get_db),
    x_user_id: UUID = Header(..., alias="X-User-ID"),
):
    """Submit quiz answers for deterministic grading."""
    # Get quiz
    result = await db.execute(
        select(Quiz).where(Quiz.id == quiz_id)
    )
    quiz = result.scalar_one_or_none()
    if quiz is None:
        return JSONResponse(
            status_code=404,
            content={
                "error": "quiz_not_found",
                "message": f"Quiz with ID '{quiz_id}' does not exist",
            },
        )

    # Validate question IDs
    valid_ids = {q["id"] for q in quiz.questions}
    invalid_ids = validate_submission_questions(submission.answers, valid_ids)
    if invalid_ids:
        return JSONResponse(
            status_code=400,
            content={
                "error": "invalid_question_ids",
                "message": "Submission contains invalid question IDs",
                "details": {"invalid_ids": invalid_ids},
            },
        )

    # Grade the quiz
    grading = grade_quiz(quiz.questions, submission.answers, quiz.passing_score)

    # Persist attempt
    attempt = QuizAttempt(
        id=uuid4(),
        user_id=x_user_id,
        quiz_id=quiz_id,
        submitted_answers=submission.answers,
        score=grading["score"],
        passed=grading["passed"],
    )
    db.add(attempt)
    await db.commit()
    await db.refresh(attempt)

    return QuizResult(
        attempt_id=attempt.id,
        quiz_id=quiz_id,
        score=grading["score"],
        passed=grading["passed"],
        passing_score=quiz.passing_score,
        total_questions=grading["total_questions"],
        correct_count=grading["correct_count"],
        per_question_feedback=[
            QuestionFeedback(
                question_id=fb["question_id"],
                submitted_answer=fb["submitted_answer"],
                correct_answer=fb["correct_answer"],
                is_correct=fb["is_correct"],
                explanation=fb["explanation"],
            )
            for fb in grading["feedback"]
        ],
    )


# --- US2: Get Attempt History ---


@router.get(
    "/users/{user_id}/quizzes/{quiz_id}/attempts",
    response_model=AttemptHistoryResponse,
    responses={
        404: {"description": "Quiz not found"},
    },
)
async def get_attempt_history(
    user_id: UUID,
    quiz_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get all attempts by a user for a specific quiz."""
    # Verify quiz exists
    result = await db.execute(
        select(Quiz).where(Quiz.id == quiz_id)
    )
    quiz = result.scalar_one_or_none()
    if quiz is None:
        return JSONResponse(
            status_code=404,
            content={
                "error": "quiz_not_found",
                "message": f"Quiz with ID '{quiz_id}' does not exist",
            },
        )

    # Get attempts
    result = await db.execute(
        select(QuizAttempt)
        .where(QuizAttempt.user_id == user_id, QuizAttempt.quiz_id == quiz_id)
        .order_by(QuizAttempt.created_at.desc())
    )
    attempts = result.scalars().all()

    best_score = max((a.score for a in attempts), default=None)

    return AttemptHistoryResponse(
        quiz_id=quiz_id,
        quiz_title=quiz.title,
        passing_score=quiz.passing_score,
        attempts=[
            AttemptSummary(
                id=a.id,
                quiz_id=a.quiz_id,
                score=a.score,
                passed=a.passed,
                created_at=a.created_at,
            )
            for a in attempts
        ],
        best_score=best_score,
        attempt_count=len(attempts),
    )
