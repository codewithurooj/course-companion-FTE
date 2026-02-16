"""
Achievement service — rule-based achievement evaluation and awarding.

All achievement logic is deterministic — no LLM calls.
"""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.achievement import Achievement, AchievementConditionType, UserAchievement
from src.models.chapter import Chapter
from src.models.course import Course
from src.models.progress import Progress, ProgressStatus
from src.models.quiz_attempt import QuizAttempt
from src.models.streak import Streak
from src.models.user import User
from src.schemas.progress import AchievementResponse, AchievementsResponse


async def _validate_user(session: AsyncSession, user_id: UUID) -> None:
    """Validate that a user exists. Raises ValueError if not."""
    result = await session.execute(
        select(User).where(User.id == user_id)
    )
    if result.scalar_one_or_none() is None:
        raise ValueError("user_not_found")


async def check_and_award_achievements(
    session: AsyncSession,
    user_id: UUID,
    trigger_type: str = "chapter_completed",
) -> list[AchievementResponse]:
    """Check and award achievements after a progress event.

    Evaluates all unearned achievements against current state.
    Awards those whose conditions are met (FR-020).
    No duplicates (FR-022) — unique constraint enforced.

    Returns list of newly awarded achievements.
    """
    # Get all achievements not yet earned by this user
    earned_subq = (
        select(UserAchievement.achievement_id)
        .where(UserAchievement.user_id == user_id)
    )
    result = await session.execute(
        select(Achievement).where(Achievement.id.notin_(earned_subq))
    )
    unearned = result.scalars().all()

    newly_awarded = []
    now = datetime.now(timezone.utc)

    for ach in unearned:
        condition_met = await _evaluate_condition(session, user_id, ach)
        if condition_met:
            ua = UserAchievement(
                user_id=user_id,
                achievement_id=ach.id,
                earned_at=now,
            )
            session.add(ua)
            newly_awarded.append(
                AchievementResponse(
                    id=ach.id,
                    name=ach.name,
                    description=ach.description,
                    icon=ach.icon,
                    earned=True,
                    earned_at=now,
                )
            )

    if newly_awarded:
        await session.flush()

    return newly_awarded


async def _evaluate_condition(
    session: AsyncSession,
    user_id: UUID,
    achievement: Achievement,
) -> bool:
    """Evaluate whether a user meets an achievement's condition."""
    ct = achievement.condition_type
    threshold = achievement.condition_threshold

    if ct == AchievementConditionType.FIRST_CHAPTER_COMPLETED:
        # Count completed chapters
        result = await session.execute(
            select(func.count(Progress.id)).where(
                and_(
                    Progress.user_id == user_id,
                    Progress.status == ProgressStatus.COMPLETED,
                )
            )
        )
        count = result.scalar_one()
        return count >= threshold

    elif ct == AchievementConditionType.COURSE_COMPLETED:
        # Check if all chapters in any course are completed
        # Get courses where user has progress
        courses_stmt = (
            select(Chapter.course_id)
            .distinct()
            .join(Progress, Progress.chapter_id == Chapter.id)
            .where(
                and_(
                    Progress.user_id == user_id,
                    Progress.status == ProgressStatus.COMPLETED,
                )
            )
        )
        result = await session.execute(courses_stmt)
        course_ids = [row[0] for row in result.all()]

        for cid in course_ids:
            # Count total chapters in course
            total_result = await session.execute(
                select(func.count(Chapter.id)).where(Chapter.course_id == cid)
            )
            total = total_result.scalar_one()

            # Count completed chapters in course for user
            completed_result = await session.execute(
                select(func.count(Progress.id)).where(
                    and_(
                        Progress.user_id == user_id,
                        Progress.status == ProgressStatus.COMPLETED,
                        Progress.chapter_id.in_(
                            select(Chapter.id).where(Chapter.course_id == cid)
                        ),
                    )
                )
            )
            completed = completed_result.scalar_one()

            if total > 0 and completed >= total:
                return True

        return False

    elif ct == AchievementConditionType.STREAK_MILESTONE:
        # Check current streak
        result = await session.execute(
            select(Streak).where(Streak.user_id == user_id)
        )
        streak = result.scalar_one_or_none()
        if streak is None:
            return False
        return streak.current_streak >= threshold

    elif ct == AchievementConditionType.QUIZ_PASSED:
        # Count passed quizzes
        result = await session.execute(
            select(func.count(QuizAttempt.id)).where(
                and_(
                    QuizAttempt.user_id == user_id,
                    QuizAttempt.passed == True,
                )
            )
        )
        count = result.scalar_one()
        return count >= threshold

    elif ct == AchievementConditionType.PERFECT_SCORE:
        # Count quizzes with 100% score
        result = await session.execute(
            select(func.count(QuizAttempt.id)).where(
                and_(
                    QuizAttempt.user_id == user_id,
                    QuizAttempt.score == 100,
                )
            )
        )
        count = result.scalar_one()
        return count >= threshold

    return False


async def get_user_achievements(
    session: AsyncSession,
    user_id: UUID,
) -> AchievementsResponse:
    """Get all achievements (earned + available) for a user.

    Returns earned achievements with earned_at and unearned with earned=False.
    """
    await _validate_user(session, user_id)

    # Get all achievements with optional user_achievement join
    result = await session.execute(
        select(
            Achievement,
            UserAchievement.earned_at,
        )
        .outerjoin(
            UserAchievement,
            and_(
                UserAchievement.achievement_id == Achievement.id,
                UserAchievement.user_id == user_id,
            ),
        )
        .order_by(Achievement.id)
    )
    rows = result.all()

    achievements = []
    earned_count = 0
    for ach, earned_at in rows:
        is_earned = earned_at is not None
        if is_earned:
            earned_count += 1
        achievements.append(
            AchievementResponse(
                id=ach.id,
                name=ach.name,
                description=ach.description,
                icon=ach.icon,
                earned=is_earned,
                earned_at=earned_at,
            )
        )

    return AchievementsResponse(
        user_id=user_id,
        earned_count=earned_count,
        total_available=len(rows),
        achievements=achievements,
    )
