"""
Search response schemas per OpenAPI contract.
"""
from uuid import UUID

from pydantic import BaseModel, Field


class SearchResult(BaseModel):
    """A single search result matching a chapter."""

    chapter_id: UUID
    chapter_title: str
    course_id: UUID
    course_title: str
    content_snippet: str = Field(
        description="Highlighted snippet with <mark> tags around matched terms"
    )
    relevance_score: float = Field(ge=0, description="PostgreSQL ts_rank score")
    chapter_order: int = Field(ge=1, description="Chapter position in course")
    is_premium: bool


class SearchResponse(BaseModel):
    """Response for GET /search endpoint."""

    query: str = Field(description="The search query (echoed back)")
    results: list[SearchResult]
    total_count: int = Field(ge=0, description="Total number of matching results")
    page: int = Field(ge=1, description="Current page number")
    page_size: int = Field(ge=1, le=50, description="Results per page")
    message: str | None = Field(
        default=None,
        description="Helpful message when no results found",
    )
