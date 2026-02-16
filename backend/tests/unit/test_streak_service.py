"""
Unit tests for streak service — pure function tests for streak calculation.
TDD RED phase: These tests must FAIL before implementation.
"""
from __future__ import annotations

import pytest
from datetime import date, timedelta
from unittest.mock import MagicMock


# ─── T027: update_streak unit tests (US4) ──────────────────────────────────


class TestUpdateStreak:
    """Test update_streak() pure function for streak calculation."""

    def _make_streak(self, current=0, longest=0, last_date=None):
        """Create a mock streak object."""
        streak = MagicMock()
        streak.current_streak = current
        streak.longest_streak = longest
        streak.last_activity_date = last_date
        return streak

    def test_same_day_activity_no_change(self):
        """Activity on same day does not change streak."""
        from src.services.streak_service import update_streak
        today = date(2026, 2, 5)
        streak = self._make_streak(current=5, longest=10, last_date=today)
        result = update_streak(streak, today)
        assert result.current_streak == 5
        assert result.longest_streak == 10

    def test_consecutive_day_increments_streak(self):
        """Activity on consecutive day increments current_streak."""
        from src.services.streak_service import update_streak
        yesterday = date(2026, 2, 4)
        today = date(2026, 2, 5)
        streak = self._make_streak(current=5, longest=10, last_date=yesterday)
        result = update_streak(streak, today)
        assert result.current_streak == 6
        assert result.last_activity_date == today

    def test_gap_day_resets_to_one(self):
        """Activity after missing a day resets to 1 per FR-015."""
        from src.services.streak_service import update_streak
        two_days_ago = date(2026, 2, 3)
        today = date(2026, 2, 5)
        streak = self._make_streak(current=5, longest=10, last_date=two_days_ago)
        result = update_streak(streak, today)
        assert result.current_streak == 1
        assert result.last_activity_date == today

    def test_longest_streak_preserved_when_current_resets(self):
        """longest_streak stays the same when current resets."""
        from src.services.streak_service import update_streak
        old_date = date(2026, 1, 1)
        today = date(2026, 2, 5)
        streak = self._make_streak(current=30, longest=30, last_date=old_date)
        result = update_streak(streak, today)
        assert result.current_streak == 1
        assert result.longest_streak == 30

    def test_longest_streak_updated_when_current_exceeds(self):
        """longest_streak updates when current surpasses it."""
        from src.services.streak_service import update_streak
        yesterday = date(2026, 2, 4)
        today = date(2026, 2, 5)
        streak = self._make_streak(current=10, longest=10, last_date=yesterday)
        result = update_streak(streak, today)
        assert result.current_streak == 11
        assert result.longest_streak == 11

    def test_first_ever_activity_initializes_to_one(self):
        """First activity ever sets current_streak=1, longest_streak=1."""
        from src.services.streak_service import update_streak
        today = date(2026, 2, 5)
        streak = self._make_streak(current=0, longest=0, last_date=None)
        result = update_streak(streak, today)
        assert result.current_streak == 1
        assert result.longest_streak == 1
        assert result.last_activity_date == today

    def test_multiple_same_day_calls_idempotent(self):
        """Calling update_streak multiple times on same day is idempotent."""
        from src.services.streak_service import update_streak
        today = date(2026, 2, 5)
        streak = self._make_streak(current=3, longest=5, last_date=today)
        # Call 3 times
        result = update_streak(streak, today)
        result = update_streak(result, today)
        result = update_streak(result, today)
        assert result.current_streak == 3
        assert result.longest_streak == 5

    def test_streak_across_utc_day_boundary(self):
        """Streak correctly handles UTC day boundaries."""
        from src.services.streak_service import update_streak
        day1 = date(2026, 2, 4)
        day2 = date(2026, 2, 5)
        streak = self._make_streak(current=1, longest=1, last_date=day1)
        result = update_streak(streak, day2)
        assert result.current_streak == 2
        assert result.longest_streak == 2

    def test_long_gap_resets_to_one(self):
        """Activity after a week gap resets to 1."""
        from src.services.streak_service import update_streak
        week_ago = date(2026, 1, 29)
        today = date(2026, 2, 5)
        streak = self._make_streak(current=15, longest=15, last_date=week_ago)
        result = update_streak(streak, today)
        assert result.current_streak == 1
        assert result.longest_streak == 15
