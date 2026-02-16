# Research: Content Management System

**Feature**: 002-content-management
**Date**: 2026-02-05
**Status**: Complete

## Research Questions

### RQ-001: Cloudflare R2 Content Retrieval Patterns

**Question**: How to efficiently retrieve markdown/JSON content from R2 for serving via FastAPI?

**Decision**: Use boto3 `get_object()` with streaming response for large files.

**Rationale**:
- boto3 handles authentication and error handling
- `get_object()` returns a streaming body suitable for large files
- For small files (<500KB), read directly into memory
- For large files (>500KB), stream to response

**Implementation Pattern**:
```python
import boto3
from botocore.exceptions import ClientError

async def get_content_from_r2(
    r2_client: boto3.client,
    bucket: str,
    content_path: str
) -> tuple[bytes, str]:
    """
    Retrieve content from R2.
    Returns: (content_bytes, content_type)
    """
    try:
        response = r2_client.get_object(Bucket=bucket, Key=content_path)
        content = response["Body"].read()
        content_type = response.get("ContentType", "text/markdown")
        return content, content_type
    except ClientError as e:
        if e.response["Error"]["Code"] == "NoSuchKey":
            raise ContentNotFoundError(f"Content not found: {content_path}")
        raise

# For streaming large content
async def stream_content_from_r2(
    r2_client: boto3.client,
    bucket: str,
    content_path: str
):
    """Stream content for large files."""
    response = r2_client.get_object(Bucket=bucket, Key=content_path)
    for chunk in response["Body"].iter_chunks(chunk_size=8192):
        yield chunk
```

**Error Handling**:
- `NoSuchKey`: Return 404 to client
- `AccessDenied`: Log error, return 500 (configuration issue)
- `ServiceUnavailable`: Return 503 with Retry-After header

**Alternatives Considered**:
- aiobotocore: Async but adds complexity without clear benefit for file reads
- Direct HTTPS requests: Reinvents S3 authentication
- Pre-signed URLs: Security risk, exposes R2 paths

---

### RQ-002: Content Versioning Implementation

**Question**: How to implement content versioning without R2 native versioning?

**Decision**: Maintain version history in PostgreSQL with versioned content paths in R2.

**Rationale**:
- Full control over version lifecycle
- Easy to query version history
- Supports rollback without R2 configuration changes

**Schema**:
```python
class ContentVersion(Base):
    __tablename__ = "content_versions"

    id: Mapped[UUID]
    chapter_id: Mapped[UUID]  # FK to chapters
    version_number: Mapped[int]  # 1, 2, 3...
    content_path: Mapped[str]  # R2 path for this version
    content_hash: Mapped[str]  # SHA-256 of content for integrity
    created_at: Mapped[datetime]
    created_by: Mapped[str | None]  # Optional: who uploaded
```

**R2 Path Convention**:
```
courses/{course_slug}/chapters/{order}_v{version}.md
# Example:
courses/python-101/chapters/01_v1.md
courses/python-101/chapters/01_v2.md
```

**Chapter Table Enhancement**:
```python
class Chapter(Base):
    # ... existing fields ...
    current_version: Mapped[int] = mapped_column(Integer, default=1)
    content_path: Mapped[str]  # Points to current version file
```

**Version Retrieval Logic**:
```python
async def get_chapter_content(
    chapter_id: UUID,
    version: int | None = None
) -> ChapterContent:
    if version is None:
        # Get current version from chapter
        chapter = await get_chapter(chapter_id)
        return await fetch_content(chapter.content_path)
    else:
        # Get specific version from history
        content_version = await get_content_version(chapter_id, version)
        if not content_version:
            raise VersionNotFoundError(f"Version {version} not found")
        return await fetch_content(content_version.content_path)
```

**Alternatives Considered**:
- R2 native versioning: Requires bucket configuration, less explicit
- Store all versions in database: Too large for content files
- Git-based versioning: Overkill for this use case

---

### RQ-003: Premium Content Gating Architecture

**Question**: How to enforce premium content gating efficiently?

**Decision**: Check access at API layer before any expensive operations.

**Rationale**:
- Fail fast for unauthorized requests
- No R2 bandwidth wasted on blocked requests
- Consistent 403 response across all content endpoints

**Access Check Flow**:
```
Request → Auth → Access Check → R2 Fetch → Response
                    ↓
              403 Forbidden (if blocked)
```

**Implementation Pattern**:
```python
from enum import Enum
from fastapi import HTTPException, Depends

class SubscriptionTier(str, Enum):
    FREE = "free"
    PREMIUM = "premium"
    PRO = "pro"
    TEAM = "team"

PREMIUM_TIERS = {SubscriptionTier.PREMIUM, SubscriptionTier.PRO, SubscriptionTier.TEAM}

def check_content_access(
    chapter: Chapter,
    user_tier: SubscriptionTier
) -> None:
    """
    Raises HTTPException if access denied.
    Free content: Always accessible
    Premium content: Requires premium, pro, or team tier
    """
    if not chapter.is_premium:
        return  # Free content, access granted

    if user_tier not in PREMIUM_TIERS:
        raise HTTPException(
            status_code=403,
            detail={
                "error": "premium_required",
                "message": "This chapter requires a premium subscription",
                "chapter_id": str(chapter.id),
                "required_tier": "premium"
            }
        )
```

**API Integration**:
```python
@router.get("/chapters/{chapter_id}")
async def get_chapter(
    chapter_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    chapter = await get_chapter_by_id(db, chapter_id)
    if not chapter:
        raise HTTPException(status_code=404, detail="Chapter not found")

    # Access check before R2 fetch
    check_content_access(chapter, user.subscription_tier)

    # Only fetch content if access granted
    content = await get_content_from_r2(chapter.content_path)
    return ChapterResponse(chapter=chapter, content=content)
```

**Alternatives Considered**:
- Middleware-based gating: Less granular, harder to customize per endpoint
- R2 signed URLs with expiration: Still exposes content path, time-based bypass risk
- Frontend-only gating: Easily bypassed, not secure

---

### RQ-004: Large Content Handling (>500KB)

**Question**: How to handle chapter content larger than 500KB without memory issues?

**Decision**: Stream content for files >500KB, direct memory load for smaller files.

**Rationale**:
- Most chapters will be <500KB (typical markdown)
- Streaming prevents memory exhaustion for edge cases
- FastAPI StreamingResponse integrates well

**Implementation Pattern**:
```python
from fastapi.responses import StreamingResponse, JSONResponse

STREAMING_THRESHOLD = 500 * 1024  # 500KB

async def get_chapter_response(
    chapter: Chapter,
    r2_client: boto3.client,
    bucket: str
) -> Response:
    """
    Returns appropriate response based on content size.
    """
    # Head request to check size without downloading
    head = r2_client.head_object(Bucket=bucket, Key=chapter.content_path)
    content_length = head.get("ContentLength", 0)
    content_type = head.get("ContentType", "text/markdown")

    if content_length > STREAMING_THRESHOLD:
        # Stream large content
        return StreamingResponse(
            stream_content_from_r2(r2_client, bucket, chapter.content_path),
            media_type=content_type,
            headers={
                "Content-Length": str(content_length),
                "X-Chapter-Id": str(chapter.id),
                "X-Content-Version": str(chapter.current_version)
            }
        )
    else:
        # Load small content into memory
        content, _ = await get_content_from_r2(r2_client, bucket, chapter.content_path)
        return JSONResponse({
            "id": str(chapter.id),
            "title": chapter.title,
            "content": content.decode("utf-8"),
            "content_type": content_type,
            "version": chapter.current_version,
            "is_premium": chapter.is_premium,
            "estimated_minutes": chapter.estimated_minutes
        })
```

**Performance Target**:
- Small content (<500KB): < 300ms (SC-002)
- Large content (>500KB): Stream starts < 300ms, full transfer depends on size

**Alternatives Considered**:
- Always stream: Overhead for small files, complicates caching
- Always load to memory: Risk of OOM for large content
- Content chunking in database: Adds complexity, fragments content

---

### RQ-005: Course List Query Performance

**Question**: How to ensure course list retrieval stays under 500ms for 100+ courses?

**Decision**: Use indexed queries with pagination and selective field loading.

**Rationale**:
- Only load fields needed for list view
- Database index on `is_published` for filtering
- Pagination prevents loading all courses at once

**Implementation Pattern**:
```python
from sqlalchemy import select
from sqlalchemy.orm import load_only

async def list_courses(
    db: AsyncSession,
    offset: int = 0,
    limit: int = 20,
    include_unpublished: bool = False
) -> list[Course]:
    """
    Efficient course list query.
    """
    query = select(Course).options(
        load_only(
            Course.id,
            Course.title,
            Course.description,
            Course.slug,
            Course.is_published
        )
    )

    if not include_unpublished:
        query = query.where(Course.is_published == True)

    query = query.order_by(Course.title).offset(offset).limit(limit)

    result = await db.execute(query)
    return result.scalars().all()
```

**Database Index**:
```sql
CREATE INDEX ix_courses_is_published ON courses(is_published) WHERE is_published = true;
```

**Response Shape**:
```json
{
  "courses": [...],
  "pagination": {
    "offset": 0,
    "limit": 20,
    "total": 87,
    "has_more": true
  }
}
```

**Alternatives Considered**:
- Load all fields: Slower, wastes bandwidth
- No pagination: Risk of slow responses with many courses
- GraphQL: Overkill for this use case

---

## Dependency Versions

Based on research, using versions from 001-foundational-infrastructure:

```
# requirements.txt (additions to 001)
# No new dependencies required - R2/boto3 already included
```

---

## Key Findings Summary

| Topic | Decision | Confidence |
|-------|----------|------------|
| R2 Content Retrieval | boto3 get_object with streaming fallback | High |
| Content Versioning | PostgreSQL history + versioned R2 paths | High |
| Premium Gating | API-layer check before R2 fetch | High |
| Large Content | Stream >500KB, memory <500KB | High |
| Course List Performance | Indexed query with pagination | High |

All research questions resolved. Ready for Phase 1 design.
