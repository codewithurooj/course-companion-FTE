"""
Progress service — business logic for progress tracking.

All operations are deterministic database reads/writes. Zero LLM calls.
"""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select, func, and_, case
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.chapter import Chapter
from src.models.course import Course
from src.models.progress import Progress, ProgressStatus
from src.models.quiz import Quiz
from src.models.quiz_attempt import QuizAttempt
from src.models.user import User
from src.schemas.progress import (
    ChapterProgressItem,
    CourseProgressResponse,
    CourseProgressSummary,
    OverallProgressResponse,
    ProgressUpdateResponse,
    QuizHistoryItem,
    QuizHistoryResponse,
)


async def _validate_user(session: AsyncSession, user_id: UUID) -> None:
    """Validate that a user exists. Raises ValueError if not."""
    result = await session.execute(
        select(User).where(User.id == user_id)
    )
    if result.scalar_one_or_none() is None:
        raise ValueError("user_not_found")


async def upsert_progress(
    session: AsyncSession,
    user_id: UUID,
    chapter_id: UUID,
    status: str,
) -> Progress:
    """Create or update progress for a user-chapter pair.

    Uses upsert pattern for atomic writes. Handles:
    - started_at: Set on first non-not_started transition
    - completed_at: Set on first completion, preserved on re-completion
    - last_accessed: Always updated (FR-011)
    - Bidirectional transitions allowed (FR-010)
    """
    # Validate chapter exists (FR-009)
    result = await session.execute(
        select(Chapter).where(Chapter.id == chapter_id)
    )
    chapter = result.scalar_one_or_none()
    if chapter is None:
        raise ValueError("chapter_not_found")

    now = datetime.now(timezone.utc)
    new_status = ProgressStatus(status)

    # Check if progress record already exists
    result = await session.execute(
        select(Progress).where(
            and_(Progress.user_id == user_id, Progress.chapter_id == chapter_id)
        )
    )
    progress = result.scalar_one_or_none()

    if progress is None:
        # Create new progress record
        progress = Progress(
            user_id=user_id,
            chapter_id=chapter_id,
            status=new_status,
            last_accessed=now,
        )
        # Set started_at if transitioning from not_started
        if new_status != ProgressStatus.NOT_STARTED:
            progress.started_at = now
        # Set completed_at if completing
        if new_status == ProgressStatus.COMPLETED:
            progress.completed_at = now
        session.add(progress)
    else:
        # Update existing progress record
        old_status = progress.status
        progress.status = new_status
        progress.last_accessed = now

        # Set started_at if first time leaving not_started
        if progress.started_at is None and new_status != ProgressStatus.NOT_STARTED:
            progress.started_at = now

        # Set completed_at only on first completion (preserve on re-completion)
        if new_status == ProgressStatus.COMPLETED and progress.completed_at is None:
            progress.completed_at = now

        # Clear completed_at if regressing from completed
        # (but only if it wasn't previously completed and we're going back)
        # Per spec: completed_at preserved on re-completion, so we don't clear it

    await session.flush()
    return progress


async def get_overall_progress(
    session: AsyncSession,
    user_id: UUID,
) -> OverallProgressResponse:
    """Get user's overall progress summary across all courses.

    Uses DB-level aggregation per research.md for efficiency.
    Only includes published courses.
    """
    await _validate_user(session, user_id)

    # Aggregate progress across all published courses
    stmt = (
        select(
            Course.id.label("course_id"),
            Course.title.label("course_title"),
            func.count(Chapter.id).label("total_chapters"),
            func.count(Progress.id).filter(
                Progress.status == ProgressStatus.COMPLETED
            ).label("completed_chapters"),
            func.count(Progress.id).filter(
                Progress.status == ProgressStatus.IN_PROGRESS
            ).label("in_progress_chapters"),
        )
        .join(Chapter, Chapter.course_id == Course.id)
        .outerjoin(
            Progress,
            and_(
                Progress.chapter_id == Chapter.id,
                Progress.user_id == user_id,
            ),
        )
        .where(Course.is_published == True)
        .group_by(Course.id, Course.title)
    )
    result = await session.execute(stmt)
    rows = result.all()

    courses = []
    total_chapters_completed = 0
    courses_in_progress = 0
    courses_completed = 0
    total_all_chapters = 0

    for row in rows:
        total = row.total_chapters
        completed = row.completed_chapters
        in_prog = row.in_progress_chapters
        pct = round(completed / total * 100, 1) if total > 0 else 0.0

        total_chapters_completed += completed
        total_all_chapters += total

        if completed == total and total > 0:
            courses_completed += 1
        elif completed > 0 or in_prog > 0:
            courses_in_progress += 1

        courses.append(
            CourseProgressSummary(
                course_id=row.course_id,
                course_title=row.course_title,
                total_chapters=total,
                completed_chapters=completed,
                in_progress_chapters=in_prog,
                completion_percentage=pct,
            )
        )

    overall_pct = (
        round(total_chapters_completed / total_all_chapters * 100, 1)
        if total_all_chapters > 0
        else 0.0
    )

    return OverallProgressResponse(
        user_id=user_id,
        total_courses=len(rows),
        courses_in_progress=courses_in_progress,
        courses_completed=courses_completed,
        total_chapters_completed=total_chapters_completed,
        overall_completion_percentage=overall_pct,
        courses=courses,
    )


async def get_course_progress(
    session: AsyncSession,
    user_id: UUID,
    course_id: UUID,
) -> CourseProgressResponse:
    """Get chapter-by-chapter progress for a specific course.

    Returns all chapters with their status, ordered by chapter.order.
    Chapters without progress records show as 'not_started'.
    """
    await _validate_user(session, user_id)

    # Validate course exists
    result = await session.execute(
        select(Course).where(Course.id == course_id)
    )
    course = result.scalar_one_or_none()
    if course is None:
        raise ValueError("course_not_found")

    # Get all chapters with progress status
    stmt = (
        select(
            Chapter.id.label("chapter_id"),
            Chapter.title,
            Chapter.order,
            func.coalesce(
                Progress.status,
                ProgressStatus.NOT_STARTED,
            ).label("status"),
            Progress.started_at,
            Progress.completed_at,
            Progress.last_accessed,
        )
        .outerjoin(
            Progress,
            and_(
                Progress.chapter_id == Chapter.id,
                Progress.user_id == user_id,
            ),
        )
        .where(Chapter.course_id == course_id)
        .order_by(Chapter.order)
    )
    result = await session.execute(stmt)
    rows = result.all()

    chapters = []
    completed_count = 0
    for row in rows:
        status_val = row.status
        if hasattr(status_val, "value"):
            status_val = status_val.value
        if status_val == "completed":
            completed_count += 1
        chapters.append(
            ChapterProgressItem(
                chapter_id=row.chapter_id,
                title=row.title,
                order=row.order,
                status=status_val,
                started_at=row.started_at,
                completed_at=row.completed_at,
                last_accessed=row.last_accessed,
            )
        )

    total = len(chapters)
    pct = round(completed_count / total * 100, 1) if total > 0 else 0.0

    return CourseProgressResponse(
        user_id=user_id,
        course_id=course_id,
        course_title=course.title,
        total_chapters=total,
        completed_chapters=completed_count,
        completion_percentage=pct,
        chapters=chapters,
    )


async def get_quiz_history(
    session: AsyncSession,
    user_id: UUID,
    course_id: UUID | None = None,
    limit: int = 50,
    offset: int = 0,
) -> QuizHistoryResponse:
    """Get user's quiz attempt history.

    Queries existing quiz_attempts table (AD-003).
    Results in reverse chronological order (FR-018).
    Supports optional course_id filter.
    """
    await _validate_user(session, user_id)

    # Base query for counting total
    count_stmt = (
        select(func.count(QuizAttempt.id))
        .where(QuizAttempt.user_id == user_id)
    )
    if course_id is not None:
        count_stmt = count_stmt.join(Quiz, Quiz.id == QuizAttempt.quiz_id)
        count_stmt = count_stmt.join(Chapter, Chapter.id == Quiz.chapter_id)
        count_stmt = count_stmt.where(Chapter.course_id == course_id)

    count_result = await session.execute(count_stmt)
    total_count = count_result.scalar_one()

    # Main query with joins
    stmt = (
        select(
            QuizAttempt.id.label("attempt_id"),
            QuizAttempt.quiz_id,
            Quiz.title.label("quiz_title"),
            Quiz.chapter_id,
            Chapter.course_id,
            QuizAttempt.score,
            QuizAttempt.passed,
            QuizAttempt.created_at.label("attempted_at"),
        )
        .join(Quiz, Quiz.id == QuizAttempt.quiz_id)
        .join(Chapter, Chapter.id == Quiz.chapter_id)
        .where(QuizAttempt.user_id == user_id)
    )

    if course_id is not None:
        stmt = stmt.where(Chapter.course_id == course_id)

    stmt = stmt.order_by(QuizAttempt.created_at.desc())
    stmt = stmt.limit(limit).offset(offset)

    result = await session.execute(stmt)
    rows = result.all()

    attempts = [
        QuizHistoryItem(
            attempt_id=row.attempt_id,
            quiz_id=row.quiz_id,
            quiz_title=row.quiz_title,
            chapter_id=row.chapter_id,
            course_id=row.course_id,
            score=row.score,
            passed=row.passed,
            attempted_at=row.attempted_at,
        )
        for row in rows
    ]

    return QuizHistoryResponse(
        user_id=user_id,
        total_attempts=total_count,
        attempts=attempts,
    )
