"""
Assessment schemas — request/response models for POST /premium/assess.
"""
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AssessmentRequest(BaseModel):
    """Request body for POST /premium/assess."""

    question: str = Field(..., min_length=1, max_length=2000)
    student_answer: str = Field(..., min_length=1, max_length=4000)
    rubric: str = Field(..., min_length=1, max_length=2000)
    max_points: int = Field(..., ge=1, le=100)


class AssessmentResult(BaseModel):
    """Response body for POST /premium/assess."""

    score: int = Field(..., ge=0)
    feedback: str
    strengths: list[str]
    areas_to_improve: list[str]
    model_answer: str
    remaining_assessments: int = Field(..., ge=0)
    evaluation_method: str = Field(..., pattern=r"^(llm|rule-based-fallback)$")


class AssessmentLogResponse(BaseModel):
    """Admin view of assessment log entry."""

    id: UUID
    user_id: UUID
    question_hash: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    estimated_cost: float
    model_used: str
    evaluation_method: str
    score: int | None
    max_points: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
