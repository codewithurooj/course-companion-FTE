"""
Common response schemas used across the API.
"""
from pydantic import BaseModel


class ErrorResponse(BaseModel):
    """Standard error response per OpenAPI contract."""

    error: str
    message: str
    details: dict | None = None
