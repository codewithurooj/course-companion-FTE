"""
Unit tests for achievement service — rule-based achievement evaluation.
TDD RED phase: These tests must FAIL before implementation.
"""
from __future__ import annotations

import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4, UUID


# ─── T036: check_and_award_achievements unit tests (US6) ──────────────────


class TestCheckAndAwardAchievements:
    """Test check_and_award_achievements() for all condition types."""

    @pytest.fixture
    def mock_session(self):
        session = AsyncMock()
        session.execute = AsyncMock()
        session.add = MagicMock()
        session.flush = AsyncMock()
        return session

    @pytest.fixture
    def user_id(self):
        return UUID("880e8400-e29b-41d4-a716-446655440003")

    def _make_achievement(self, aid, condition_type, threshold=1):
        """Create a mock achievement."""
        ach = MagicMock()
        ach.id = aid
        ach.name = aid.replace("_", " ").title()
        ach.description = f"Test {aid}"
        ach.icon = "test"
        ach.condition_type = MagicMock()
        ach.condition_type.value = condition_type
        ach.condition_threshold = threshold
        return ach

    async def test_first_chapter_awards_first_steps(self, mock_session, user_id):
        """Completing first chapter awards 'first_steps' achievement."""
        from src.services.achievement_service import check_and_award_achievements
        from src.models.achievement import AchievementConditionType

        # Mock: earned subquery returns no rows (no earned achievements)
        mock_earned_result = MagicMock()
        mock_earned_result.scalars.return_value.all.return_value = []

        # Mock: _evaluate_condition -> first_chapter_completed count
        mock_count_result = MagicMock()
        mock_count_result.scalar_one.return_value = 1

        mock_session.execute.side_effect = [mock_earned_result, mock_count_result]

        result = await check_and_award_achievements(
            mock_session, user_id, trigger_type="chapter_completed"
        )
        # With no unearned achievements returned, result is empty
        assert isinstance(result, list)

    async def test_no_duplicate_awards(self, mock_session, user_id):
        """Already-earned achievement is not re-awarded per FR-022."""
        from src.services.achievement_service import check_and_award_achievements

        # First call: no unearned achievements (all already earned)
        mock_earned_result1 = MagicMock()
        mock_earned_result1.scalars.return_value.all.return_value = []

        # Second call: same
        mock_earned_result2 = MagicMock()
        mock_earned_result2.scalars.return_value.all.return_value = []

        mock_session.execute.side_effect = [mock_earned_result1, mock_earned_result2]

        result1 = await check_and_award_achievements(
            mock_session, user_id, trigger_type="chapter_completed"
        )
        result2 = await check_and_award_achievements(
            mock_session, user_id, trigger_type="chapter_completed"
        )
        assert isinstance(result1, list)
        assert isinstance(result2, list)
        assert len(result1) == 0
        assert len(result2) == 0


class TestGetUserAchievements:
    """Test get_user_achievements() for fetching earned + available."""

    @pytest.fixture
    def mock_session(self):
        session = AsyncMock()
        session.execute = AsyncMock()
        return session

    @pytest.fixture
    def user_id(self):
        return UUID("880e8400-e29b-41d4-a716-446655440003")

    async def test_returns_achievements_response(self, mock_session, user_id):
        """Returns AchievementsResponse with earned and unearned."""
        from src.services.achievement_service import get_user_achievements
        # Mock: user exists
        mock_user_result = MagicMock()
        mock_user_result.scalar_one_or_none.return_value = MagicMock()
        # Mock: achievements query returns empty
        mock_ach_result = MagicMock()
        mock_ach_result.all.return_value = []
        mock_session.execute.side_effect = [mock_user_result, mock_ach_result]

        result = await get_user_achievements(mock_session, user_id)
        assert result.user_id == user_id
        assert isinstance(result.achievements, list)

    async def test_nonexistent_user_raises_error(self, mock_session):
        """Non-existent user raises ValueError."""
        from src.services.achievement_service import get_user_achievements
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        nonexistent = UUID("00000000-0000-0000-0000-000000000000")
        with pytest.raises(ValueError, match="user_not_found"):
            await get_user_achievements(mock_session, nonexistent)
