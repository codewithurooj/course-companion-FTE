"""
SearchService — handles full-text search using PostgreSQL tsvector/tsquery.
Phase 1: Deterministic keyword search, zero LLM calls.
"""
import logging
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

# Maximum query length per spec edge case
MAX_QUERY_LENGTH = 200


class SearchService:
    """Service for searching course content using PostgreSQL FTS."""

    async def search(
        self,
        session: AsyncSession,
        query: str,
        course_id: UUID | None = None,
        chapter_id: UUID | None = None,
        content_type: str | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> dict:
        """
        Search chapters using PostgreSQL full-text search.

        Args:
            session: Async database session.
            query: Search query string.
            course_id: Optional course filter.
            chapter_id: Optional chapter filter.
            content_type: Optional content type filter (text, quiz, example).
            page: Page number (1-based).
            page_size: Results per page (max 50).

        Returns:
            Dict with query, results, total_count, page, page_size, message.
        """
        # Sanitize input
        query = query.strip()[:MAX_QUERY_LENGTH]

        # Build WHERE clause and params
        where_clauses = ["ch.search_vector @@ websearch_to_tsquery('english', :query)"]
        params: dict = {"query": query}

        if course_id is not None:
            where_clauses.append("ch.course_id = :course_id")
            params["course_id"] = str(course_id)

        if chapter_id is not None:
            where_clauses.append("ch.id = :chapter_id")
            params["chapter_id"] = str(chapter_id)

        if content_type is not None:
            where_clauses.append("ch.content_type = :content_type")
            params["content_type"] = content_type

        where_sql = " AND ".join(where_clauses)

        # Count total matches
        count_sql = text(f"""
            SELECT COUNT(*)
            FROM chapters ch
            WHERE {where_sql}
        """)
        count_result = await session.execute(count_sql, params)
        total_count = count_result.scalar_one()

        # Fetch paginated results with relevance ranking and snippets
        offset = (page - 1) * page_size
        params["limit"] = page_size
        params["offset"] = offset

        search_sql = text(f"""
            SELECT
                ch.id AS chapter_id,
                ch.title AS chapter_title,
                ch.course_id AS course_id,
                c.title AS course_title,
                ts_headline(
                    'english',
                    COALESCE(ch.searchable_content, ch.title),
                    websearch_to_tsquery('english', :query),
                    'StartSel=<mark>, StopSel=</mark>, MaxWords=35, MinWords=15, MaxFragments=3'
                ) AS snippet,
                ts_rank(ch.search_vector, websearch_to_tsquery('english', :query)) AS rank,
                ch."order" AS "order",
                ch.is_premium AS is_premium
            FROM chapters ch
            JOIN courses c ON c.id = ch.course_id
            WHERE {where_sql}
            ORDER BY rank DESC
            LIMIT :limit OFFSET :offset
        """)

        search_result = await session.execute(search_sql, params)
        rows = search_result.fetchall()

        results = []
        for row in rows:
            mapping = row._mapping
            results.append({
                "chapter_id": mapping["chapter_id"],
                "chapter_title": mapping["chapter_title"],
                "course_id": mapping["course_id"],
                "course_title": mapping["course_title"],
                "content_snippet": mapping["snippet"],
                "relevance_score": float(mapping["rank"]),
                "chapter_order": mapping["order"],
                "is_premium": mapping["is_premium"],
            })

        # Build response
        message = None
        if total_count == 0:
            message = (
                f"No results found for '{query}'. "
                "Try different keywords or browse courses."
            )

        return {
            "query": query,
            "results": results,
            "total_count": total_count,
            "page": page,
            "page_size": page_size,
            "message": message,
        }


# Singleton instance
_search_service: SearchService | None = None


def get_search_service() -> SearchService:
    """Get or create singleton SearchService instance."""
    global _search_service
    if _search_service is None:
        _search_service = SearchService()
    return _search_service
