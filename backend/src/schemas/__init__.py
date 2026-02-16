"""
Schemas package — re-exports all Pydantic schemas.
"""
from src.schemas.common import ErrorResponse
from src.schemas.health import ComponentHealth, HealthResponse, HealthStatus
from src.schemas.course import (
    ChapterPreview,
    CourseListItem,
    CourseDetail,
    PaginationMeta,
    CoursesListResponse,
)
from src.schemas.chapter import (
    ChapterListItem,
    ChapterContent,
    ChapterListResponse,
    ContentVersionInfo,
)
from src.schemas.errors import ErrorCode, ErrorDetail, HTTPError
from src.schemas.progress import (
    ProgressUpdateRequest,
    ProgressUpdateResponse,
    CourseProgressSummary,
    OverallProgressResponse,
    ChapterProgressItem,
    CourseProgressResponse,
    StreakResponse,
    QuizHistoryItem,
    QuizHistoryResponse,
    AchievementResponse,
    AchievementsResponse,
)
from src.schemas.navigation import (
    ChapterMetadata,
    NextChapterResponse,
    PreviousChapterResponse,
    TOCChapter,
    TableOfContentsResponse,
    CurrentChapterResponse,
    NavigationErrorCode,
    compute_is_locked,
)

__all__ = [
    # Common
    "ErrorResponse",
    # Health
    "ComponentHealth",
    "HealthResponse",
    "HealthStatus",
    # Course
    "ChapterPreview",
    "CourseListItem",
    "CourseDetail",
    "PaginationMeta",
    "CoursesListResponse",
    # Chapter
    "ChapterListItem",
    "ChapterContent",
    "ChapterListResponse",
    "ContentVersionInfo",
    # Errors
    "ErrorCode",
    "ErrorDetail",
    "HTTPError",
    # Navigation
    "ChapterMetadata",
    "NextChapterResponse",
    "PreviousChapterResponse",
    "TOCChapter",
    "TableOfContentsResponse",
    "CurrentChapterResponse",
    "NavigationErrorCode",
    "compute_is_locked",
    # Progress
    "ProgressUpdateRequest",
    "ProgressUpdateResponse",
    "CourseProgressSummary",
    "OverallProgressResponse",
    "ChapterProgressItem",
    "CourseProgressResponse",
    "StreakResponse",
    "QuizHistoryItem",
    "QuizHistoryResponse",
    "AchievementResponse",
    "AchievementsResponse",
]
