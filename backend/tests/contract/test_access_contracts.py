"""
Contract tests for Access Control API schemas.
Verify response schemas match OpenAPI contract.
TDD RED PHASE: These tests define the contract.
"""
import pytest
from uuid import uuid4

from pydantic import ValidationError

from src.schemas.access import AccessDecision, UpgradePrompt


class TestUpgradePromptContract:
    """Verify UpgradePrompt matches OpenAPI contract."""

    def test_requires_required_tier(self):
        """required_tier is required per contract."""
        with pytest.raises(ValidationError):
            UpgradePrompt(
                benefits=["All chapters"],
                price="$9.99/mo",
                cta_text="Upgrade",
            )

    def test_requires_benefits(self):
        """benefits is required per contract."""
        with pytest.raises(ValidationError):
            UpgradePrompt(
                required_tier="premium",
                price="$9.99/mo",
                cta_text="Upgrade",
            )

    def test_requires_price(self):
        """price is required per contract."""
        with pytest.raises(ValidationError):
            UpgradePrompt(
                required_tier="premium",
                benefits=["All chapters"],
                cta_text="Upgrade",
            )

    def test_requires_cta_text(self):
        """cta_text is required per contract."""
        with pytest.raises(ValidationError):
            UpgradePrompt(
                required_tier="premium",
                benefits=["All chapters"],
                price="$9.99/mo",
            )

    def test_valid_upgrade_prompt(self):
        """Valid UpgradePrompt with all required fields."""
        prompt = UpgradePrompt(
            required_tier="premium",
            benefits=["Access to all chapters", "Progress tracking"],
            price="$9.99/mo",
            cta_text="Upgrade to Premium",
        )
        assert prompt.required_tier == "premium"
        assert len(prompt.benefits) == 2
        assert prompt.price == "$9.99/mo"


class TestAccessDecisionContract:
    """Verify AccessDecision matches OpenAPI contract."""

    def test_requires_allowed(self):
        """allowed is required per contract."""
        with pytest.raises(ValidationError):
            AccessDecision(
                user_tier="free",
                chapter_id=uuid4(),
                chapter_title="Test",
            )

    def test_requires_user_tier(self):
        """user_tier is required per contract."""
        with pytest.raises(ValidationError):
            AccessDecision(
                allowed=True,
                chapter_id=uuid4(),
                chapter_title="Test",
            )

    def test_requires_chapter_id(self):
        """chapter_id is required per contract."""
        with pytest.raises(ValidationError):
            AccessDecision(
                allowed=True,
                user_tier="free",
                chapter_title="Test",
            )

    def test_requires_chapter_title(self):
        """chapter_title is required per contract."""
        with pytest.raises(ValidationError):
            AccessDecision(
                allowed=True,
                user_tier="free",
                chapter_id=uuid4(),
            )

    def test_granted_has_null_upgrade_prompt(self):
        """When allowed=true, upgrade_prompt defaults to None."""
        decision = AccessDecision(
            allowed=True,
            user_tier="premium",
            chapter_id=uuid4(),
            chapter_title="Test Chapter",
        )
        assert decision.allowed is True
        assert decision.required_tier is None
        assert decision.upgrade_prompt is None

    def test_denied_has_upgrade_prompt(self):
        """When allowed=false, upgrade_prompt should be present."""
        prompt = UpgradePrompt(
            required_tier="premium",
            benefits=["All chapters"],
            price="$9.99/mo",
            cta_text="Upgrade",
        )
        decision = AccessDecision(
            allowed=False,
            user_tier="free",
            chapter_id=uuid4(),
            chapter_title="Advanced Patterns",
            required_tier="premium",
            upgrade_prompt=prompt,
        )
        assert decision.allowed is False
        assert decision.required_tier == "premium"
        assert decision.upgrade_prompt is not None
        assert decision.upgrade_prompt.price == "$9.99/mo"

    def test_valid_granted_decision(self):
        """Valid granted AccessDecision."""
        decision = AccessDecision(
            allowed=True,
            user_tier="free",
            chapter_id=uuid4(),
            chapter_title="Getting Started",
        )
        assert decision.allowed is True
        assert decision.user_tier == "free"
