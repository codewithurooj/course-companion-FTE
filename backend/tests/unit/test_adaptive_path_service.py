"""
Unit tests for AdaptivePathService — LearningProfile aggregation and path generation.
TDD RED phase: Tests must FAIL before implementation.
"""
from datetime import datetime, timezone, timedelta
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from src.schemas.learning_profile import LearningProfile
from src.services.adaptive_path_service import AdaptivePathService, MINIMUM_QUIZZES
from src.services.llm_service import LLMResponse, LLMServiceError


# ─── T023: LearningProfile aggregation tests ────────────────────────────────


def _make_quiz_attempt(quiz_id, chapter_id, chapter_title, score, created_at=None):
    """Create a mock quiz attempt."""
    attempt = MagicMock()
    attempt.quiz_id = quiz_id
    attempt.score = score
    attempt.created_at = created_at or datetime.now(timezone.utc)
    attempt.quiz = MagicMock()
    attempt.quiz.chapter_id = chapter_id
    attempt.quiz.chapter = MagicMock()
    attempt.quiz.chapter.title = chapter_title
    return attempt


def _make_progress(chapter_id, status="completed", started_at=None, completed_at=None, last_accessed=None):
    """Create a mock progress record."""
    prog = MagicMock()
    prog.chapter_id = chapter_id
    prog.status = MagicMock(value=status)
    prog.started_at = started_at
    prog.completed_at = completed_at
    prog.last_accessed = last_accessed or datetime.now(timezone.utc)
    return prog


def _make_chapter(chapter_id, title):
    """Create a mock chapter."""
    ch = MagicMock()
    ch.id = chapter_id
    ch.title = title
    return ch


class TestBuildLearningProfile:
    """Test build_learning_profile aggregation logic."""

    @pytest.mark.asyncio
    async def test_computes_quiz_scores_correctly(self):
        """Quiz scores grouped by quiz_id, best score across attempts."""
        mock_llm = AsyncMock()
        service = AdaptivePathService(llm_service=mock_llm)

        user_id = uuid4()
        quiz_id_1 = uuid4()
        quiz_id_2 = uuid4()
        ch_id_1 = uuid4()
        ch_id_2 = uuid4()

        attempts = [
            _make_quiz_attempt(quiz_id_1, ch_id_1, "Chapter 1", 60),
            _make_quiz_attempt(quiz_id_1, ch_id_1, "Chapter 1", 75),  # better score
            _make_quiz_attempt(quiz_id_2, ch_id_2, "Chapter 2", 95),
        ]
        chapters = [
            _make_chapter(ch_id_1, "Chapter 1"),
            _make_chapter(ch_id_2, "Chapter 2"),
        ]

        profile = await service.build_learning_profile(user_id, attempts, [], chapters)

        assert profile.total_quizzes_taken == 3
        assert len(profile.quiz_scores) == 2
        score_map = {qs.quiz_id: qs.best_score for qs in profile.quiz_scores}
        assert score_map[quiz_id_1] == 75
        assert score_map[quiz_id_2] == 95

    @pytest.mark.asyncio
    async def test_computes_average_score(self):
        """Average score across unique quizzes."""
        mock_llm = AsyncMock()
        service = AdaptivePathService(llm_service=mock_llm)

        quiz_id_1 = uuid4()
        quiz_id_2 = uuid4()
        ch_id_1 = uuid4()
        ch_id_2 = uuid4()

        attempts = [
            _make_quiz_attempt(quiz_id_1, ch_id_1, "Ch1", 60),
            _make_quiz_attempt(quiz_id_2, ch_id_2, "Ch2", 80),
        ]
        chapters = [_make_chapter(ch_id_1, "Ch1"), _make_chapter(ch_id_2, "Ch2")]

        profile = await service.build_learning_profile(uuid4(), attempts, [], chapters)
        assert profile.average_score == 70.0

    @pytest.mark.asyncio
    async def test_identifies_struggle_areas(self):
        """Chapters with score < 70% are struggle areas."""
        mock_llm = AsyncMock()
        service = AdaptivePathService(llm_service=mock_llm)

        qid1, qid2 = uuid4(), uuid4()
        cid1, cid2 = uuid4(), uuid4()

        attempts = [
            _make_quiz_attempt(qid1, cid1, "Hard Chapter", 55),
            _make_quiz_attempt(qid2, cid2, "Easy Chapter", 90),
        ]
        chapters = [_make_chapter(cid1, "Hard Chapter"), _make_chapter(cid2, "Easy Chapter")]

        profile = await service.build_learning_profile(uuid4(), attempts, [], chapters)
        assert "Hard Chapter" in profile.struggle_areas
        assert "Easy Chapter" not in profile.struggle_areas

    @pytest.mark.asyncio
    async def test_identifies_strengths(self):
        """Chapters with score >= 90% are strengths."""
        mock_llm = AsyncMock()
        service = AdaptivePathService(llm_service=mock_llm)

        qid1, qid2 = uuid4(), uuid4()
        cid1, cid2 = uuid4(), uuid4()

        attempts = [
            _make_quiz_attempt(qid1, cid1, "Strong Topic", 95),
            _make_quiz_attempt(qid2, cid2, "Weak Topic", 50),
        ]
        chapters = [_make_chapter(cid1, "Strong Topic"), _make_chapter(cid2, "Weak Topic")]

        profile = await service.build_learning_profile(uuid4(), attempts, [], chapters)
        assert "Strong Topic" in profile.strengths
        assert "Weak Topic" not in profile.strengths

    @pytest.mark.asyncio
    async def test_computes_time_spent(self):
        """Time spent computed from started_at -> completed_at/last_accessed."""
        mock_llm = AsyncMock()
        service = AdaptivePathService(llm_service=mock_llm)

        ch_id = uuid4()
        started = datetime.now(timezone.utc) - timedelta(minutes=30)
        completed = datetime.now(timezone.utc)

        progress = [_make_progress(ch_id, "completed", started, completed)]
        chapters = [_make_chapter(ch_id, "Chapter 1")]

        profile = await service.build_learning_profile(uuid4(), [], progress, chapters)
        assert len(profile.chapter_progress) == 1
        assert profile.chapter_progress[0].time_spent_minutes >= 29.0
        assert str(ch_id) in profile.time_spent


# ─── T025-T029: generate_path tests ─────────────────────────────────────────


class TestGeneratePath:
    """Test the generate_path orchestration method."""

    @pytest.mark.asyncio
    async def test_insufficient_quizzes_raises_value_error(self):
        """Less than 2 quizzes -> ValueError."""
        mock_llm = AsyncMock()
        service = AdaptivePathService(llm_service=mock_llm)

        one_attempt = [_make_quiz_attempt(uuid4(), uuid4(), "Ch1", 80)]

        with pytest.raises(ValueError, match="Insufficient quiz data"):
            await service.generate_path(
                user_id=uuid4(),
                quiz_attempts=one_attempt,
            )

    @pytest.mark.asyncio
    async def test_mastery_returns_congratulations(self):
        """All scores 90%+ -> congratulations, no LLM call."""
        mock_llm = AsyncMock()
        service = AdaptivePathService(llm_service=mock_llm)

        qid1, qid2 = uuid4(), uuid4()
        cid1, cid2 = uuid4(), uuid4()
        attempts = [
            _make_quiz_attempt(qid1, cid1, "Ch1", 95),
            _make_quiz_attempt(qid2, cid2, "Ch2", 92),
        ]
        chapters = [_make_chapter(cid1, "Ch1"), _make_chapter(cid2, "Ch2")]

        result = await service.generate_path(
            user_id=uuid4(),
            quiz_attempts=attempts,
            chapters=chapters,
        )

        assert "Congratulations" in result.reasoning
        assert result.recommended_chapters == []
        mock_llm.generate.assert_not_called()

    @pytest.mark.asyncio
    async def test_successful_path_generation_with_mock_llm(self):
        """Successful path generation with mocked LLM."""
        import json
        ch_id = str(uuid4())
        mock_llm = AsyncMock()
        mock_llm.generate = AsyncMock(return_value=LLMResponse(
            text=json.dumps({
                "recommended_chapters": [{
                    "chapter_id": ch_id,
                    "chapter_title": "Python Basics",
                    "priority": 1,
                    "reason": "Needs review",
                }],
                "focus_areas": ["variables"],
                "estimated_study_time_minutes": 30,
                "reasoning": "Focus on basics first.",
            }),
            input_tokens=500,
            output_tokens=300,
        ))

        service = AdaptivePathService(llm_service=mock_llm)

        qid1, qid2 = uuid4(), uuid4()
        cid1, cid2 = uuid4(), uuid4()
        attempts = [
            _make_quiz_attempt(qid1, cid1, "Ch1", 50),
            _make_quiz_attempt(qid2, cid2, "Ch2", 75),
        ]
        chapters = [_make_chapter(cid1, "Ch1"), _make_chapter(cid2, "Ch2")]

        result = await service.generate_path(
            user_id=uuid4(),
            quiz_attempts=attempts,
            chapters=chapters,
        )

        assert len(result.recommended_chapters) == 1
        assert result.focus_areas == ["variables"]
        assert result.estimated_study_time_minutes == 30
        mock_llm.generate.assert_called_once()

    @pytest.mark.asyncio
    async def test_llm_error_propagates(self):
        """LLM service error propagates as LLMServiceError."""
        mock_llm = AsyncMock()
        mock_llm.generate = AsyncMock(side_effect=LLMServiceError("Service down"))

        service = AdaptivePathService(llm_service=mock_llm)

        qid1, qid2 = uuid4(), uuid4()
        cid1, cid2 = uuid4(), uuid4()
        attempts = [
            _make_quiz_attempt(qid1, cid1, "Ch1", 50),
            _make_quiz_attempt(qid2, cid2, "Ch2", 60),
        ]
        chapters = [_make_chapter(cid1, "Ch1"), _make_chapter(cid2, "Ch2")]

        with pytest.raises(LLMServiceError):
            await service.generate_path(
                user_id=uuid4(),
                quiz_attempts=attempts,
                chapters=chapters,
            )
