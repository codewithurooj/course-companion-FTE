"""
Premium feature schemas — matching contracts/openapi.yaml.
"""
from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, Field


class FocusPreference(str, Enum):
    WEAKEST_AREAS = "weakest_areas"
    UPCOMING_CONTENT = "upcoming_content"
    REVIEW_ALL = "review_all"


class AdaptivePathRequest(BaseModel):
    focus_preference: FocusPreference = FocusPreference.WEAKEST_AREAS


class RecommendedChapter(BaseModel):
    chapter_id: UUID
    chapter_title: str
    priority: int = Field(ge=1)
    reason: str


class AdaptivePathResponse(BaseModel):
    recommended_chapters: list[RecommendedChapter]
    focus_areas: list[str]
    estimated_study_time_minutes: int = Field(ge=0)
    reasoning: str
    generated_at: datetime
    usage_warning: str | None = None


class UpgradePrompt(BaseModel):
    price: str | None = None
    benefits: list[str] = []
    cta_text: str | None = None


class PremiumAccessDenied(BaseModel):
    error: str = "premium_access_denied"
    detail: str
    required_tier: str
    upgrade_prompt: UpgradePrompt | None = None
    renewal_required: bool = False


class InsufficientDataError(BaseModel):
    error: str = "insufficient_data"
    detail: str
    minimum_quizzes_required: int
    quizzes_completed: int
    suggestions: list[str] = []


class CostCeilingReached(BaseModel):
    error: str = "cost_ceiling_reached"
    detail: str
    reset_date: str
    current_usage_usd: float | None = None
    monthly_limit_usd: float | None = None


class ServiceUnavailableError(BaseModel):
    error: str = "ai_service_unavailable"
    detail: str
    retry_after_seconds: int | None = None
