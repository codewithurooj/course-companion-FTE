"""
Achievement models — catalog of badges and user-earned achievements.
"""
from __future__ import annotations

from enum import Enum
from datetime import datetime
from uuid import UUID

from sqlalchemy import String, Integer, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy import Enum as SQLEnum, func
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base


class AchievementConditionType(str, Enum):
    FIRST_CHAPTER_COMPLETED = "first_chapter_completed"
    COURSE_COMPLETED = "course_completed"
    STREAK_MILESTONE = "streak_milestone"
    QUIZ_PASSED = "quiz_passed"
    PERFECT_SCORE = "perfect_score"


class Achievement(Base):
    """Achievement catalog — predefined badges with rule-based conditions."""
    __tablename__ = "achievements"

    # Override UUID PK with string slug PK
    id: Mapped[str] = mapped_column(
        String(50),
        primary_key=True,
    )
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    description: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )
    icon: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    condition_type: Mapped[AchievementConditionType] = mapped_column(
        SQLEnum(AchievementConditionType),
        nullable=False,
    )
    condition_threshold: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
    )


class UserAchievement(Base):
    """Join table representing an earned achievement for a specific user."""
    __tablename__ = "user_achievements"

    user_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    achievement_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("achievements.id", ondelete="CASCADE"),
        nullable=False,
    )
    earned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    # Relationships
    user: Mapped["User"] = relationship()
    achievement: Mapped["Achievement"] = relationship()

    __table_args__ = (
        UniqueConstraint(
            "user_id", "achievement_id",
            name="uq_user_achievement",
        ),
    )
