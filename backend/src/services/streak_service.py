"""
Streak service — streak calculation and update logic.

Pure functions for deterministic streak tracking based on UTC day boundaries.
"""
from __future__ import annotations

from datetime import date, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.streak import Streak


def update_streak(streak: Streak, today: date) -> Streak:
    """Update streak based on today's UTC date.

    Rules (FR-012 through FR-015):
    - Same day: No change (already counted)
    - Yesterday: Increment current_streak
    - Older or None: Reset current_streak to 1
    - Always update longest_streak if current exceeds it
    """
    if streak.last_activity_date == today:
        return streak  # Already counted today

    if streak.last_activity_date == today - timedelta(days=1):
        streak.current_streak += 1
    else:
        streak.current_streak = 1

    streak.longest_streak = max(streak.longest_streak, streak.current_streak)
    streak.last_activity_date = today
    return streak


async def get_or_create_streak(session: AsyncSession, user_id: UUID) -> Streak:
    """Get or create a streak record for a user."""
    result = await session.execute(
        select(Streak).where(Streak.user_id == user_id)
    )
    streak = result.scalar_one_or_none()

    if streak is None:
        streak = Streak(
            user_id=user_id,
            current_streak=0,
            longest_streak=0,
            last_activity_date=None,
        )
        session.add(streak)
        await session.flush()

    return streak
