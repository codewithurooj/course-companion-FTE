"""
POST /premium/adaptive-path — Generate personalized learning path.
Phase 2 hybrid-intelligence feature. Pro-tier only, user-initiated (FR-004).
"""
import re

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from src.api.premium.dependencies import get_current_user, require_pro_tier
from src.models.user import User
from src.schemas.premium import AdaptivePathRequest, AdaptivePathResponse
from src.services.adaptive_path_service import get_adaptive_path_service
from src.services.llm_service import LLMServiceError

router = APIRouter()


def _parse_quiz_count_from_error(msg: str) -> int:
    """Extract quizzes_completed count from ValueError message."""
    match = re.search(r"(\d+) quizzes completed", msg)
    return int(match.group(1)) if match else 0


@router.post("/adaptive-path", response_model=AdaptivePathResponse)
async def generate_adaptive_path(
    request: AdaptivePathRequest = AdaptivePathRequest(),
    user: User = Depends(get_current_user),
):
    """Generate a personalized learning path for the authenticated Pro-tier user."""
    # Tier check
    require_pro_tier(user)

    try:
        result = await get_adaptive_path_service().generate_path(
            user_id=user.id,
            focus_preference=request.focus_preference,
        )
        return result
    except ValueError as e:
        # Insufficient quiz data
        quizzes_completed = _parse_quiz_count_from_error(str(e))
        return JSONResponse(
            status_code=422,
            content={
                "error": "insufficient_data",
                "detail": str(e),
                "minimum_quizzes_required": 2,
                "quizzes_completed": quizzes_completed,
                "suggestions": [
                    "Complete at least 2 chapter quizzes to enable personalized recommendations.",
                    "Try the Chapter 1 and Chapter 2 quizzes to get started.",
                ],
            },
        )
    except LLMServiceError as e:
        return JSONResponse(
            status_code=503,
            content={
                "error": "ai_service_unavailable",
                "detail": str(e),
                "retry_after_seconds": e.retry_after,
            },
        )
