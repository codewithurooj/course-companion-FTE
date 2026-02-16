"""
Quiz Pydantic schemas for API request/response validation.
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class QuestionType(str, Enum):
    MULTIPLE_CHOICE = "multiple_choice"
    TRUE_FALSE = "true_false"
    FILL_IN_BLANK = "fill_in_blank"


class QuestionOptionResponse(BaseModel):
    """Option without correct flag."""
    id: str
    text: str


class QuestionResponse(BaseModel):
    """Question without correct answer (for quiz display)."""
    id: str
    question_type: str
    prompt: str
    options: list[QuestionOptionResponse] | None = None


class QuizResponse(BaseModel):
    """Quiz for student to take (answers hidden)."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    chapter_id: UUID
    title: str
    passing_score: int
    question_count: int
    questions: list[QuestionResponse]


class QuizSubmission(BaseModel):
    """Student's quiz answers."""
    answers: dict[str, str | bool] = Field(
        ...,
        description="Map of question_id to answer",
    )


class QuestionFeedback(BaseModel):
    """Feedback for a single question."""
    question_id: str
    submitted_answer: str | bool | None
    correct_answer: str | bool
    is_correct: bool
    explanation: str


class QuizResult(BaseModel):
    """Graded quiz result with all feedback."""
    attempt_id: UUID
    quiz_id: UUID
    score: int = Field(..., ge=0, le=100, description="Percentage score")
    passed: bool
    passing_score: int
    total_questions: int
    correct_count: int
    per_question_feedback: list[QuestionFeedback]


class AttemptSummary(BaseModel):
    """Summary of a past attempt."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    quiz_id: UUID
    score: int
    passed: bool
    created_at: datetime


class AttemptHistoryResponse(BaseModel):
    """User's attempt history for a quiz."""
    quiz_id: UUID
    quiz_title: str
    passing_score: int
    attempts: list[AttemptSummary]
    best_score: int | None
    attempt_count: int
