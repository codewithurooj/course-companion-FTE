"""
Access Control API endpoint.
GET /access/check — Check user access to chapter content.
"""
import logging
from uuid import UUID

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db
from src.models.user import User
from src.models.chapter import Chapter
from src.services.access_service import get_access_service
from src.schemas.access import AccessDecision, UpgradePrompt
from src.schemas.errors import ErrorCode, ErrorDetail, HTTPError

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Access Control"])


async def _lookup_user_and_chapter(
    session: AsyncSession,
    user_id: UUID,
    chapter_id: UUID,
) -> tuple:
    """Look up user and chapter from DB. Returns (user, chapter) or (None, None)."""
    user_result = await session.execute(
        select(User).where(User.id == user_id)
    )
    user = user_result.scalar_one_or_none()

    chapter_result = await session.execute(
        select(Chapter).where(Chapter.id == chapter_id)
    )
    chapter = chapter_result.scalar_one_or_none()

    return user, chapter


@router.get(
    "/access/check",
    response_model=AccessDecision,
    responses={
        404: {"model": HTTPError, "description": "User or chapter not found"},
    },
    summary="Check content access for a user",
    description=(
        "Verifies whether a user can access a specific chapter based on their "
        "subscription tier. Returns a structured access decision with an "
        "upgrade prompt when access is denied. Zero LLM calls."
    ),
)
async def check_access(
    user_id: UUID = Query(..., description="The user's UUID"),
    chapter_id: UUID = Query(..., description="The chapter UUID to check access for"),
    session: AsyncSession = Depends(get_db),
):
    """Check if a user can access a specific chapter."""
    user, chapter = await _lookup_user_and_chapter(session, user_id, chapter_id)

    if user is None:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(
                error=ErrorCode.NOT_FOUND,
                message="User not found",
                details={"user_id": str(user_id)},
            ).model_dump(),
        )

    if chapter is None:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(
                error=ErrorCode.NOT_FOUND,
                message="Chapter not found",
                details={"chapter_id": str(chapter_id)},
            ).model_dump(),
        )

    access_service = get_access_service()
    decision = access_service.get_access_decision(chapter, user.subscription_tier)

    # Build response
    upgrade_prompt = None
    if decision["upgrade_prompt"]:
        upgrade_prompt = UpgradePrompt(**decision["upgrade_prompt"])

    return AccessDecision(
        allowed=decision["allowed"],
        user_tier=decision["user_tier"],
        chapter_id=decision["chapter_id"],
        chapter_title=decision["chapter_title"],
        required_tier=decision["required_tier"],
        upgrade_prompt=upgrade_prompt,
    )
