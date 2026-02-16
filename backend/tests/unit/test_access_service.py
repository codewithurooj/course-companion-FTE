"""
Unit tests for AccessService.
TDD: Tests for premium content gating and access decisions.
"""
import pytest
from unittest.mock import MagicMock
from uuid import uuid4

from src.models.user import SubscriptionTier
from src.services.access_service import (
    AccessService,
    AccessDeniedError,
    TIER_CONFIG,
)


class TestAccessServiceCheckChapterAccess:
    """Unit tests for AccessService.check_chapter_access method (US3)."""

    def test_grants_free_content_to_all_tiers(self):
        """check_chapter_access grants access to free content for all tiers."""
        service = AccessService()

        for tier in SubscriptionTier:
            mock_chapter = MagicMock(is_premium=False, id="test-id")
            result = service.check_chapter_access(mock_chapter, tier)
            assert result is True

    def test_grants_free_content_to_anonymous(self):
        """check_chapter_access grants access to free content for None tier."""
        service = AccessService()
        mock_chapter = MagicMock(is_premium=False, id="test-id")

        result = service.check_chapter_access(mock_chapter, None)

        assert result is True

    def test_blocks_premium_content_for_free_tier(self):
        """check_chapter_access blocks premium content for free tier."""
        service = AccessService()
        mock_chapter = MagicMock(is_premium=True, id="test-id")

        with pytest.raises(AccessDeniedError) as exc_info:
            service.check_chapter_access(mock_chapter, SubscriptionTier.FREE)

        assert exc_info.value.required_tier == "premium"

    def test_grants_premium_content_to_premium_tier(self):
        """check_chapter_access grants premium content to premium tier."""
        service = AccessService()
        mock_chapter = MagicMock(is_premium=True, id="test-id")

        result = service.check_chapter_access(mock_chapter, SubscriptionTier.PREMIUM)

        assert result is True

    def test_grants_premium_content_to_pro_tier(self):
        """check_chapter_access grants premium content to pro tier."""
        service = AccessService()
        mock_chapter = MagicMock(is_premium=True, id="test-id")

        result = service.check_chapter_access(mock_chapter, SubscriptionTier.PRO)

        assert result is True

    def test_grants_premium_content_to_team_tier(self):
        """check_chapter_access grants premium content to team tier."""
        service = AccessService()
        mock_chapter = MagicMock(is_premium=True, id="test-id")

        result = service.check_chapter_access(mock_chapter, SubscriptionTier.TEAM)

        assert result is True

    def test_handles_string_tier_lowercase(self):
        """check_chapter_access handles string tier values (lowercase)."""
        service = AccessService()
        mock_chapter = MagicMock(is_premium=True, id="test-id")

        result = service.check_chapter_access(mock_chapter, "premium")

        assert result is True

    def test_handles_string_tier_uppercase(self):
        """check_chapter_access handles string tier values (mixed case)."""
        service = AccessService()
        mock_chapter = MagicMock(is_premium=True, id="test-id")

        result = service.check_chapter_access(mock_chapter, "Premium")

        assert result is True

    def test_invalid_string_tier_treated_as_free(self):
        """check_chapter_access treats invalid string tier as free."""
        service = AccessService()
        mock_chapter = MagicMock(is_premium=True, id="test-id")

        with pytest.raises(AccessDeniedError):
            service.check_chapter_access(mock_chapter, "invalid_tier")


class TestAccessServiceCanAccessChapter:
    """Unit tests for AccessService.can_access_chapter (non-raising variant)."""

    def test_can_access_returns_true_for_granted(self):
        """can_access_chapter returns True when access is granted."""
        service = AccessService()
        mock_chapter = MagicMock(is_premium=False, id="test-id")

        result = service.can_access_chapter(mock_chapter, SubscriptionTier.FREE)

        assert result is True

    def test_can_access_returns_false_for_denied(self):
        """can_access_chapter returns False when access is denied."""
        service = AccessService()
        mock_chapter = MagicMock(is_premium=True, id="test-id")

        result = service.can_access_chapter(mock_chapter, SubscriptionTier.FREE)

        assert result is False


class TestAccessServiceGetAccessDecision:
    """Unit tests for AccessService.get_access_decision (US2)."""

    def _chapter(self, order=1, is_premium=False, title="Test Chapter"):
        ch = MagicMock()
        ch.id = uuid4()
        ch.order = order
        ch.is_premium = is_premium
        ch.title = title
        return ch

    def test_free_user_chapter_1_allowed(self):
        """Free user + chapter order 1 → allowed=true."""
        service = AccessService()
        ch = self._chapter(order=1, is_premium=False)
        result = service.get_access_decision(ch, SubscriptionTier.FREE)
        assert result["allowed"] is True
        assert result["upgrade_prompt"] is None

    def test_free_user_chapter_3_allowed(self):
        """Free user + chapter order 3 → allowed=true."""
        service = AccessService()
        ch = self._chapter(order=3, is_premium=False)
        result = service.get_access_decision(ch, SubscriptionTier.FREE)
        assert result["allowed"] is True

    def test_free_user_chapter_4_premium_denied(self):
        """Free user + chapter order 4 (premium) → allowed=false."""
        service = AccessService()
        ch = self._chapter(order=4, is_premium=True)
        result = service.get_access_decision(ch, SubscriptionTier.FREE)
        assert result["allowed"] is False
        assert result["required_tier"] == "premium"
        assert result["upgrade_prompt"] is not None

    def test_free_user_is_premium_true_denied(self):
        """Free user + is_premium=true chapter → denied."""
        service = AccessService()
        ch = self._chapter(order=2, is_premium=True)
        result = service.get_access_decision(ch, SubscriptionTier.FREE)
        assert result["allowed"] is False

    def test_premium_user_any_chapter_allowed(self):
        """Premium user + any chapter → allowed=true."""
        service = AccessService()
        ch = self._chapter(order=10, is_premium=True)
        result = service.get_access_decision(ch, SubscriptionTier.PREMIUM)
        assert result["allowed"] is True
        assert result["user_tier"] == "premium"

    def test_pro_user_any_chapter_allowed(self):
        """Pro user + any chapter → allowed=true."""
        service = AccessService()
        ch = self._chapter(order=10, is_premium=True)
        result = service.get_access_decision(ch, SubscriptionTier.PRO)
        assert result["allowed"] is True

    def test_team_user_any_chapter_allowed(self):
        """Team user + any chapter → allowed=true."""
        service = AccessService()
        ch = self._chapter(order=10, is_premium=True)
        result = service.get_access_decision(ch, SubscriptionTier.TEAM)
        assert result["allowed"] is True

    def test_none_tier_treated_as_free(self):
        """User with None tier → treated as free."""
        service = AccessService()
        ch = self._chapter(order=4, is_premium=True)
        result = service.get_access_decision(ch, None)
        assert result["allowed"] is False
        assert result["user_tier"] == "free"

    def test_invalid_string_tier_treated_as_free(self):
        """Invalid string tier → treated as free."""
        service = AccessService()
        ch = self._chapter(order=4, is_premium=True)
        result = service.get_access_decision(ch, "invalid_tier")
        assert result["allowed"] is False
        assert result["user_tier"] == "free"

    def test_decision_includes_chapter_info(self):
        """Decision includes chapter_id and chapter_title."""
        service = AccessService()
        ch = self._chapter(title="Advanced Patterns")
        result = service.get_access_decision(ch, SubscriptionTier.FREE)
        assert result["chapter_id"] == ch.id
        assert result["chapter_title"] == "Advanced Patterns"


class TestTierConfig:
    """Unit tests for TIER_CONFIG content (US3 - Upgrade Prompts)."""

    def test_tier_config_has_premium(self):
        """TIER_CONFIG has premium tier."""
        assert "premium" in TIER_CONFIG

    def test_tier_config_has_pro(self):
        """TIER_CONFIG has pro tier."""
        assert "pro" in TIER_CONFIG

    def test_tier_config_has_team(self):
        """TIER_CONFIG has team tier."""
        assert "team" in TIER_CONFIG

    def test_premium_tier_price(self):
        """Premium tier price is $9.99/mo."""
        assert TIER_CONFIG["premium"]["price"] == "$9.99/mo"

    def test_pro_tier_price(self):
        """Pro tier price is $19.99/mo."""
        assert TIER_CONFIG["pro"]["price"] == "$19.99/mo"

    def test_team_tier_price(self):
        """Team tier price is $49.99/mo."""
        assert TIER_CONFIG["team"]["price"] == "$49.99/mo"

    def test_each_tier_has_at_least_2_benefits(self):
        """Each tier has at least 2 benefits listed."""
        for tier_name, config in TIER_CONFIG.items():
            assert len(config["benefits"]) >= 2, f"{tier_name} has < 2 benefits"

    def test_each_tier_has_cta_text(self):
        """Each tier has non-empty cta_text."""
        for tier_name, config in TIER_CONFIG.items():
            assert config["cta_text"], f"{tier_name} has empty cta_text"

    def test_pro_mentions_premium(self):
        """Pro tier benefits mention 'Everything in Premium'."""
        benefits = TIER_CONFIG["pro"]["benefits"]
        assert any("Everything in Premium" in b for b in benefits)

    def test_team_mentions_pro(self):
        """Team tier benefits mention 'Everything in Pro'."""
        benefits = TIER_CONFIG["team"]["benefits"]
        assert any("Everything in Pro" in b for b in benefits)

    def test_upgrade_prompt_from_denied_access(self):
        """Denied access produces upgrade prompt with correct structure."""
        service = AccessService()
        ch = MagicMock()
        ch.id = uuid4()
        ch.order = 5
        ch.is_premium = True
        ch.title = "Advanced"

        result = service.get_access_decision(ch, SubscriptionTier.FREE)
        prompt = result["upgrade_prompt"]

        assert prompt is not None
        assert prompt["required_tier"] == "premium"
        assert isinstance(prompt["benefits"], list)
        assert len(prompt["benefits"]) > 0
        assert prompt["price"] == "$9.99/mo"
        assert prompt["cta_text"] != ""
