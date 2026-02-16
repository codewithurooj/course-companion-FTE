"""
Assessment endpoint — POST /premium/assess for LLM-graded free-form evaluation.
"""
from fastapi import APIRouter, Depends

from src.api.premium.dependencies import get_current_user
from src.models.user import User
from src.schemas.assessment import AssessmentRequest, AssessmentResult
from src.services.assessment_service import grade_assessment

router = APIRouter()


@router.post("/assess", response_model=AssessmentResult)
async def submit_assessment(
    request: AssessmentRequest,
    user: User = Depends(get_current_user),
) -> AssessmentResult:
    """Submit a free-form answer for LLM-based evaluation."""
    return await grade_assessment(user, request)
