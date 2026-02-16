"""
Search API endpoint.
GET /search — Full-text search across course content.
"""
import logging
from enum import Enum
from uuid import UUID

from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db
from src.services.search_service import get_search_service
from src.schemas.search import SearchResponse
from src.schemas.errors import ErrorCode, ErrorDetail, HTTPError

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Search"])


class ContentTypeFilter(str, Enum):
    """Allowed content type filter values."""

    TEXT = "text"
    QUIZ = "quiz"
    EXAMPLE = "example"


@router.get(
    "/search",
    response_model=SearchResponse,
    responses={
        503: {"model": HTTPError, "description": "Database unavailable"},
    },
    summary="Search course content",
    description=(
        "Full-text search across chapter titles and content using PostgreSQL FTS. "
        "Returns paginated results ranked by relevance with highlighted snippets. "
        "Zero LLM calls — purely deterministic keyword matching."
    ),
)
async def search_content(
    q: str = Query(
        ...,
        min_length=1,
        max_length=200,
        description="Search query string (max 200 characters)",
    ),
    course_id: UUID | None = Query(
        default=None,
        description="Filter results to a specific course",
    ),
    chapter_id: UUID | None = Query(
        default=None,
        description="Filter results to a specific chapter",
    ),
    content_type: ContentTypeFilter | None = Query(
        default=None,
        description="Filter by content type: text, quiz, or example",
    ),
    page: int = Query(
        default=1,
        ge=1,
        description="Page number (1-based)",
    ),
    page_size: int = Query(
        default=10,
        ge=1,
        le=50,
        description="Number of results per page (max 50)",
    ),
    session: AsyncSession = Depends(get_db),
):
    """Search course content with full-text search."""
    search_service = get_search_service()

    try:
        result = await search_service.search(
            session=session,
            query=q,
            course_id=course_id,
            chapter_id=chapter_id,
            content_type=content_type.value if content_type else None,
            page=page,
            page_size=page_size,
        )
    except Exception as e:
        logger.error("Search failed: %s", str(e))
        return JSONResponse(
            status_code=503,
            content=ErrorDetail(
                error=ErrorCode.SERVICE_UNAVAILABLE,
                message="Search temporarily unavailable",
                details={"retry_after": 30},
            ).model_dump(),
        )

    return SearchResponse(**result)
