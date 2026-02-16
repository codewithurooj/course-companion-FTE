"""
Error response schemas per OpenAPI contract.
"""
from enum import Enum

from pydantic import BaseModel


class ErrorCode(str, Enum):
    """Standardized error codes per OpenAPI contract."""

    NOT_FOUND = "not_found"
    PREMIUM_REQUIRED = "premium_required"
    VERSION_NOT_FOUND = "version_not_found"
    SERVICE_UNAVAILABLE = "service_unavailable"
    INTERNAL_ERROR = "internal_error"
    INVALID_QUERY = "invalid_query"


class ErrorDetail(BaseModel):
    """Detailed error information."""

    error: ErrorCode
    message: str
    details: dict | None = None


class ChatGPTErrorResponse(BaseModel):
    """Error response schema for ChatGPT Action endpoints per data-model.md."""

    error: str
    message: str
    suggestion: str | None = None


class HTTPError(BaseModel):
    """HTTP error response wrapper."""

    detail: ErrorDetail
