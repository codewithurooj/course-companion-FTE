"""
Usage tracking schemas — matching contracts/openapi.yaml.
"""
from datetime import datetime, date
from uuid import UUID

from pydantic import BaseModel


class UsageSummaryResponse(BaseModel):
    billing_cycle_start: date
    billing_cycle_end: date
    total_requests: int
    total_input_tokens: int
    total_output_tokens: int
    total_cost_usd: float
    monthly_limit_usd: float
    remaining_usd: float
    usage_percentage: float


class UsageDetailRecord(BaseModel):
    id: UUID
    feature: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    model_id: str | None = None
    created_at: datetime


class UsageDetailsResponse(BaseModel):
    records: list[UsageDetailRecord]
    total: int
    page: int
    per_page: int
