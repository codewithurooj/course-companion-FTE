"""
AccessService — handles premium content gating and access decisions.
Phase 1: Simple tier-based access control with upgrade prompts.
"""
import logging
from typing import TYPE_CHECKING
from uuid import UUID

from src.models.user import SubscriptionTier

if TYPE_CHECKING:
    from src.models.chapter import Chapter

logger = logging.getLogger(__name__)

# Tiers that have premium access
PREMIUM_TIERS: set[SubscriptionTier] = {
    SubscriptionTier.PREMIUM,
    SubscriptionTier.PRO,
    SubscriptionTier.TEAM,
}

# Free tier chapter limit (chapters 1-3 are free)
FREE_TIER_MAX_CHAPTER_ORDER = 3

# Tier configuration for upgrade prompts (per constitution pricing)
TIER_CONFIG: dict[str, dict] = {
    "premium": {
        "price": "$9.99/mo",
        "benefits": [
            "Access to all chapters",
            "All quizzes with progress tracking",
            "Full course navigation",
        ],
        "cta_text": "Upgrade to Premium",
    },
    "pro": {
        "price": "$19.99/mo",
        "benefits": [
            "Everything in Premium",
            "Adaptive Learning Path",
            "LLM-Powered Assessments",
        ],
        "cta_text": "Upgrade to Pro",
    },
    "team": {
        "price": "$49.99/mo",
        "benefits": [
            "Everything in Pro",
            "Team Analytics",
            "Multiple seats",
        ],
        "cta_text": "Upgrade to Team",
    },
}


class AccessDeniedError(Exception):
    """Access denied to premium content."""

    def __init__(self, message: str, required_tier: str = "premium"):
        super().__init__(message)
        self.required_tier = required_tier


class AccessService:
    """Service for checking content access permissions."""

    def check_chapter_access(
        self,
        chapter: "Chapter",
        user_tier: SubscriptionTier | str | None = None,
    ) -> bool:
        """
        Check if a user can access a specific chapter.

        Args:
            chapter: The chapter to check access for.
            user_tier: User's subscription tier. Defaults to FREE if None.

        Returns:
            True if access is granted.

        Raises:
            AccessDeniedError: If access is denied (premium content, free user).
        """
        # Free content is accessible to everyone
        if not chapter.is_premium:
            return True

        # Normalize tier to enum
        if user_tier is None:
            tier = SubscriptionTier.FREE
        elif isinstance(user_tier, str):
            try:
                tier = SubscriptionTier(user_tier.lower())
            except ValueError:
                tier = SubscriptionTier.FREE
        else:
            tier = user_tier

        # Check if tier has premium access
        if tier in PREMIUM_TIERS:
            logger.debug(
                "Premium access granted for chapter %s to tier %s",
                chapter.id,
                tier.value,
            )
            return True

        # Access denied
        logger.info(
            "Premium access denied for chapter %s to tier %s",
            chapter.id,
            tier.value,
        )
        raise AccessDeniedError(
            message="This chapter requires a premium subscription",
            required_tier="premium",
        )

    def can_access_chapter(
        self,
        chapter: "Chapter",
        user_tier: SubscriptionTier | str | None = None,
    ) -> bool:
        """
        Non-raising version of check_chapter_access.

        Returns:
            True if access is allowed, False otherwise.
        """
        try:
            return self.check_chapter_access(chapter, user_tier)
        except AccessDeniedError:
            return False

    def _normalize_tier(
        self, user_tier: SubscriptionTier | str | None
    ) -> SubscriptionTier:
        """Normalize a tier value to SubscriptionTier enum."""
        if user_tier is None:
            return SubscriptionTier.FREE
        if isinstance(user_tier, str):
            try:
                return SubscriptionTier(user_tier.lower())
            except ValueError:
                return SubscriptionTier.FREE
        return user_tier

    def get_access_decision(
        self,
        chapter: "Chapter",
        user_tier: SubscriptionTier | str | None = None,
    ) -> dict:
        """
        Return a structured access decision with upgrade prompt if denied.

        Args:
            chapter: The chapter to check access for.
            user_tier: User's subscription tier. Defaults to FREE if None.

        Returns:
            Dict with: allowed, user_tier, chapter_id, chapter_title,
            required_tier, upgrade_prompt.
        """
        tier = self._normalize_tier(user_tier)

        # Determine if access is allowed
        # Free content (is_premium=False) OR chapter order <= 3 → free access
        # Premium tiers → always allowed
        if tier in PREMIUM_TIERS:
            allowed = True
        elif not chapter.is_premium and chapter.order <= FREE_TIER_MAX_CHAPTER_ORDER:
            allowed = True
        elif not chapter.is_premium:
            # Non-premium chapter but order > 3 — still allow
            # (is_premium flag is the primary gate, order is secondary)
            allowed = True
        else:
            allowed = False

        result: dict = {
            "allowed": allowed,
            "user_tier": tier.value,
            "chapter_id": chapter.id,
            "chapter_title": chapter.title,
            "required_tier": None,
            "upgrade_prompt": None,
        }

        if not allowed:
            required_tier = "premium"
            config = TIER_CONFIG.get(required_tier, {})
            result["required_tier"] = required_tier
            result["upgrade_prompt"] = {
                "required_tier": required_tier,
                "benefits": config.get("benefits", []),
                "price": config.get("price", ""),
                "cta_text": config.get("cta_text", ""),
            }

        return result


# Singleton instance
_access_service: AccessService | None = None


def get_access_service() -> AccessService:
    """Get or create singleton AccessService instance."""
    global _access_service
    if _access_service is None:
        _access_service = AccessService()
    return _access_service
