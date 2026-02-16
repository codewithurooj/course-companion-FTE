"""
QuizAttempt model — represents a single quiz submission by a user.
"""
from __future__ import annotations

from uuid import UUID

from sqlalchemy import Integer, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    user_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    quiz_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("quizzes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    submitted_answers: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
    )
    score: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    passed: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
    )

    # Relationships
    user: Mapped["User"] = relationship()
    quiz: Mapped["Quiz"] = relationship(back_populates="attempts")
