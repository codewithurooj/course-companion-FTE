"""
Premium endpoint dependencies — Pro-tier access gating.
"""
from datetime import datetime, timezone

from fastapi import HTTPException
from fastapi.responses import JSONResponse

from src.models.user import User, SubscriptionTier
from src.services.access_service import TIER_CONFIG


# Tiers that qualify for premium/hybrid features
PRO_TIERS: set[SubscriptionTier] = {
    SubscriptionTier.PRO,
    SubscriptionTier.TEAM,
}


def _build_upgrade_prompt() -> dict:
    """Build upgrade prompt for non-Pro users."""
    config = TIER_CONFIG.get("pro", {})
    return {
        "price": config.get("price", "$19.99/mo"),
        "benefits": config.get("benefits", []),
        "cta_text": config.get("cta_text", "Upgrade to Pro"),
    }


def require_pro_tier(user: User) -> User:
    """
    FastAPI dependency that checks user has Pro+ tier with active subscription.

    Returns the user if access is granted.
    Raises HTTPException(403) with PremiumAccessDenied body if denied.
    """
    # Check if subscription expired
    if (
        user.subscription_tier in PRO_TIERS
        and user.subscription_expires_at is not None
        and user.subscription_expires_at < datetime.now(timezone.utc)
    ):
        raise HTTPException(
            status_code=403,
            detail={
                "error": "premium_access_denied",
                "detail": "Your Pro subscription has expired. Renew to continue using premium features.",
                "required_tier": "pro",
                "upgrade_prompt": _build_upgrade_prompt(),
                "renewal_required": True,
            },
        )

    # Check tier
    if user.subscription_tier not in PRO_TIERS:
        tier_name = user.subscription_tier.value
        raise HTTPException(
            status_code=403,
            detail={
                "error": "premium_access_denied",
                "detail": f"This feature requires a Pro subscription. Your current tier is '{tier_name}'.",
                "required_tier": "pro",
                "upgrade_prompt": _build_upgrade_prompt(),
                "renewal_required": False,
            },
        )

    return user


async def get_current_user() -> User:
    """
    Placeholder dependency for resolving the current authenticated user.
    In production, this would validate the API key and resolve the user from DB.
    This is overridden in tests.
    """
    raise HTTPException(status_code=401, detail="Not authenticated")
