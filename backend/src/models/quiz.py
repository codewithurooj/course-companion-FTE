"""
Quiz model — represents an assessment tied to a chapter.
"""
from __future__ import annotations

from enum import Enum
from uuid import UUID

from sqlalchemy import String, Integer, ForeignKey, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base


class QuizType(str, Enum):
    PRACTICE = "practice"
    GRADED = "graded"


class Quiz(Base):
    __tablename__ = "quizzes"

    chapter_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("chapters.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    questions: Mapped[dict] = mapped_column(JSONB, nullable=False)
    passing_score: Mapped[int] = mapped_column(
        Integer, default=70, nullable=False
    )
    quiz_type: Mapped[QuizType] = mapped_column(
        SQLEnum(QuizType), default=QuizType.PRACTICE, nullable=False
    )

    chapter: Mapped["Chapter"] = relationship(back_populates="quiz")
    attempts: Mapped[list["QuizAttempt"]] = relationship(
        back_populates="quiz",
        cascade="all, delete-orphan",
    )
