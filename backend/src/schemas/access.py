"""
Access control response schemas per OpenAPI contract.
"""
from uuid import UUID

from pydantic import BaseModel, Field


class UpgradePrompt(BaseModel):
    """Upgrade information shown when access is denied."""

    required_tier: str = Field(description="Tier needed for access")
    benefits: list[str] = Field(description="Benefits of upgrading")
    price: str = Field(description="Display price, e.g. '$9.99/mo'")
    cta_text: str = Field(description="Call-to-action button text")


class AccessDecision(BaseModel):
    """Response for GET /access/check endpoint."""

    allowed: bool = Field(description="Whether the user can access the chapter")
    user_tier: str = Field(description="The user's current subscription tier")
    chapter_id: UUID
    chapter_title: str
    required_tier: str | None = Field(
        default=None,
        description="Minimum tier needed for access (null if access granted)",
    )
    upgrade_prompt: UpgradePrompt | None = Field(
        default=None,
        description="Present only when access is denied",
    )
