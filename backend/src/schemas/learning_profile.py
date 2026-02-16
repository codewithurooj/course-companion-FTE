"""
LearningProfile and related computed view schemas — not persisted, built on-demand.
"""
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class QuizScoreEntry(BaseModel):
    quiz_id: UUID
    chapter_id: UUID
    chapter_title: str
    best_score: int
    attempts: int
    last_attempt_at: datetime


class ChapterProgressEntry(BaseModel):
    chapter_id: UUID
    chapter_title: str
    status: str  # not_started / in_progress / completed
    time_spent_minutes: float


class LearningProfile(BaseModel):
    user_id: UUID
    quiz_scores: list[QuizScoreEntry]
    chapter_progress: list[ChapterProgressEntry]
    total_quizzes_taken: int
    average_score: float
    struggle_areas: list[str]
    strengths: list[str]
    time_spent: dict[str, float]  # chapter_id str -> minutes
