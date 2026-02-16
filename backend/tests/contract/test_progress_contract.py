"""
Contract tests for progress tracking API schemas.
Validate request/response shapes against contracts/openapi.yaml.
"""
import pytest
from uuid import uuid4, UUID
from datetime import datetime, date, timezone

from pydantic import ValidationError


# ─── ProgressUpdateRequest ─────────────────────────────────────────────────


class TestProgressUpdateRequestContract:
    """Validate ProgressUpdateRequest schema shape."""

    def test_valid_in_progress(self):
        from src.schemas.progress import ProgressUpdateRequest
        req = ProgressUpdateRequest(status="in_progress")
        assert req.status == "in_progress"

    def test_valid_completed(self):
        from src.schemas.progress import ProgressUpdateRequest
        req = ProgressUpdateRequest(status="completed")
        assert req.status == "completed"

    def test_valid_not_started(self):
        from src.schemas.progress import ProgressUpdateRequest
        req = ProgressUpdateRequest(status="not_started")
        assert req.status == "not_started"

    def test_invalid_status_rejected(self):
        from src.schemas.progress import ProgressUpdateRequest
        with pytest.raises(ValidationError):
            ProgressUpdateRequest(status="invalid_status")

    def test_missing_status_rejected(self):
        from src.schemas.progress import ProgressUpdateRequest
        with pytest.raises(ValidationError):
            ProgressUpdateRequest()


# ─── ProgressUpdateResponse ────────────────────────────────────────────────


class TestProgressUpdateResponseContract:
    """Validate ProgressUpdateResponse schema shape."""

    def test_required_fields_present(self):
        from src.schemas.progress import ProgressUpdateResponse
        resp = ProgressUpdateResponse(
            user_id=uuid4(),
            chapter_id=uuid4(),
            status="completed",
            started_at=datetime.now(timezone.utc),
            completed_at=datetime.now(timezone.utc),
            last_accessed=datetime.now(timezone.utc),
        )
        assert resp.status == "completed"
        assert resp.newly_awarded_achievements == []

    def test_nullable_fields(self):
        from src.schemas.progress import ProgressUpdateResponse
        resp = ProgressUpdateResponse(
            user_id=uuid4(),
            chapter_id=uuid4(),
            status="in_progress",
            started_at=None,
            completed_at=None,
            last_accessed=datetime.now(timezone.utc),
        )
        assert resp.started_at is None
        assert resp.completed_at is None

    def test_with_achievements(self):
        from src.schemas.progress import ProgressUpdateResponse, AchievementResponse
        ach = AchievementResponse(
            id="first_steps",
            name="First Steps",
            description="Complete your first chapter",
            icon="footprints",
            earned=True,
            earned_at=datetime.now(timezone.utc),
        )
        resp = ProgressUpdateResponse(
            user_id=uuid4(),
            chapter_id=uuid4(),
            status="completed",
            started_at=None,
            completed_at=datetime.now(timezone.utc),
            last_accessed=datetime.now(timezone.utc),
            newly_awarded_achievements=[ach],
        )
        assert len(resp.newly_awarded_achievements) == 1
        assert resp.newly_awarded_achievements[0].id == "first_steps"


# ─── OverallProgressResponse ──────────────────────────────────────────────


class TestOverallProgressResponseContract:
    """Validate OverallProgressResponse schema shape."""

    def test_required_fields(self):
        from src.schemas.progress import OverallProgressResponse
        resp = OverallProgressResponse(
            user_id=uuid4(),
            total_courses=3,
            courses_in_progress=2,
            courses_completed=1,
            total_chapters_completed=15,
            overall_completion_percentage=62.5,
            courses=[],
        )
        assert resp.total_courses == 3
        assert resp.overall_completion_percentage == 62.5

    def test_with_course_summaries(self):
        from src.schemas.progress import OverallProgressResponse, CourseProgressSummary
        course = CourseProgressSummary(
            course_id=uuid4(),
            course_title="Python Fundamentals",
            total_chapters=10,
            completed_chapters=5,
            in_progress_chapters=1,
            completion_percentage=50.0,
        )
        resp = OverallProgressResponse(
            user_id=uuid4(),
            total_courses=1,
            courses_in_progress=1,
            courses_completed=0,
            total_chapters_completed=5,
            overall_completion_percentage=50.0,
            courses=[course],
        )
        assert len(resp.courses) == 1
        assert resp.courses[0].course_title == "Python Fundamentals"

    def test_percentage_range_validation(self):
        from src.schemas.progress import OverallProgressResponse
        with pytest.raises(ValidationError):
            OverallProgressResponse(
                user_id=uuid4(),
                total_courses=1,
                courses_in_progress=0,
                courses_completed=0,
                total_chapters_completed=0,
                overall_completion_percentage=101.0,
                courses=[],
            )


# ─── CourseProgressResponse ────────────────────────────────────────────────


class TestCourseProgressResponseContract:
    """Validate CourseProgressResponse schema shape."""

    def test_required_fields(self):
        from src.schemas.progress import CourseProgressResponse
        resp = CourseProgressResponse(
            user_id=uuid4(),
            course_id=uuid4(),
            course_title="Advanced FastAPI",
            total_chapters=8,
            completed_chapters=3,
            completion_percentage=37.5,
            chapters=[],
        )
        assert resp.total_chapters == 8

    def test_with_chapter_items(self):
        from src.schemas.progress import CourseProgressResponse, ChapterProgressItem
        chapter = ChapterProgressItem(
            chapter_id=uuid4(),
            title="Introduction",
            order=1,
            status="completed",
            started_at=datetime.now(timezone.utc),
            completed_at=datetime.now(timezone.utc),
            last_accessed=datetime.now(timezone.utc),
        )
        resp = CourseProgressResponse(
            user_id=uuid4(),
            course_id=uuid4(),
            course_title="Test",
            total_chapters=1,
            completed_chapters=1,
            completion_percentage=100.0,
            chapters=[chapter],
        )
        assert len(resp.chapters) == 1
        assert resp.chapters[0].status == "completed"

    def test_chapter_nullable_timestamps(self):
        from src.schemas.progress import ChapterProgressItem
        chapter = ChapterProgressItem(
            chapter_id=uuid4(),
            title="Not Started",
            order=1,
            status="not_started",
            started_at=None,
            completed_at=None,
            last_accessed=None,
        )
        assert chapter.started_at is None


# ─── StreakResponse ────────────────────────────────────────────────────────


class TestStreakResponseContract:
    """Validate StreakResponse schema shape."""

    def test_active_streak(self):
        from src.schemas.progress import StreakResponse
        resp = StreakResponse(
            user_id=uuid4(),
            current_streak=7,
            longest_streak=15,
            last_activity_date=date.today(),
        )
        assert resp.current_streak == 7
        assert resp.longest_streak == 15

    def test_no_activity(self):
        from src.schemas.progress import StreakResponse
        resp = StreakResponse(
            user_id=uuid4(),
            current_streak=0,
            longest_streak=0,
            last_activity_date=None,
        )
        assert resp.last_activity_date is None

    def test_negative_streak_rejected(self):
        from src.schemas.progress import StreakResponse
        with pytest.raises(ValidationError):
            StreakResponse(
                user_id=uuid4(),
                current_streak=-1,
                longest_streak=0,
                last_activity_date=None,
            )


# ─── QuizHistoryResponse ──────────────────────────────────────────────────


class TestQuizHistoryResponseContract:
    """Validate QuizHistoryResponse schema shape."""

    def test_with_attempts(self):
        from src.schemas.progress import QuizHistoryResponse, QuizHistoryItem
        item = QuizHistoryItem(
            attempt_id=uuid4(),
            quiz_id=uuid4(),
            quiz_title="Python Basics Quiz",
            chapter_id=uuid4(),
            course_id=uuid4(),
            score=85,
            passed=True,
            attempted_at=datetime.now(timezone.utc),
        )
        resp = QuizHistoryResponse(
            user_id=uuid4(),
            total_attempts=1,
            attempts=[item],
        )
        assert resp.total_attempts == 1
        assert resp.attempts[0].score == 85

    def test_empty_history(self):
        from src.schemas.progress import QuizHistoryResponse
        resp = QuizHistoryResponse(
            user_id=uuid4(),
            total_attempts=0,
            attempts=[],
        )
        assert resp.attempts == []

    def test_score_range_validation(self):
        from src.schemas.progress import QuizHistoryItem
        with pytest.raises(ValidationError):
            QuizHistoryItem(
                attempt_id=uuid4(),
                quiz_id=uuid4(),
                quiz_title="Test",
                chapter_id=uuid4(),
                course_id=uuid4(),
                score=101,
                passed=True,
                attempted_at=datetime.now(timezone.utc),
            )


# ─── AchievementsResponse ─────────────────────────────────────────────────


class TestAchievementsResponseContract:
    """Validate AchievementsResponse schema shape."""

    def test_with_mixed_achievements(self):
        from src.schemas.progress import AchievementsResponse, AchievementResponse
        earned = AchievementResponse(
            id="first_steps",
            name="First Steps",
            description="Complete your first chapter",
            icon="footprints",
            earned=True,
            earned_at=datetime.now(timezone.utc),
        )
        unearned = AchievementResponse(
            id="bookworm",
            name="Bookworm",
            description="Complete 10 chapters",
            icon="books",
            earned=False,
            earned_at=None,
        )
        resp = AchievementsResponse(
            user_id=uuid4(),
            earned_count=1,
            total_available=2,
            achievements=[earned, unearned],
        )
        assert resp.earned_count == 1
        assert resp.total_available == 2
        assert resp.achievements[0].earned is True
        assert resp.achievements[1].earned is False
        assert resp.achievements[1].earned_at is None

    def test_no_achievements(self):
        from src.schemas.progress import AchievementsResponse
        resp = AchievementsResponse(
            user_id=uuid4(),
            earned_count=0,
            total_available=8,
            achievements=[],
        )
        assert resp.achievements == []
