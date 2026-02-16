"""
GET /premium/usage — Monthly usage summary.
GET /premium/usage/details — Detailed usage breakdown.
Phase 2 premium feature. Pro-tier only.
"""
from fastapi import APIRouter, Depends, Query

from src.api.premium.dependencies import get_current_user, require_pro_tier
from src.models.user import User
from src.schemas.usage import UsageSummaryResponse, UsageDetailsResponse
from src.services.usage_service import get_usage_service

router = APIRouter()


@router.get("/usage", response_model=UsageSummaryResponse)
async def get_usage_summary(
    user: User = Depends(get_current_user),
):
    """Get the authenticated Pro-tier user's monthly premium feature usage summary."""
    require_pro_tier(user)
    service = get_usage_service()
    return service.get_summary_response(user_id=user.id)


@router.get("/usage/details", response_model=UsageDetailsResponse)
async def get_usage_details(
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    user: User = Depends(get_current_user),
):
    """Get detailed breakdown of premium feature usage."""
    require_pro_tier(user)
    service = get_usage_service()
    return service.get_details_response(user_id=user.id, page=page, per_page=per_page)
