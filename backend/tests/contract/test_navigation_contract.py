"""
Contract tests for navigation schemas.
Validates response shapes match OpenAPI contract.
"""
import pytest
from uuid import uuid4
from datetime import datetime, timezone

from src.schemas.navigation import (
    ChapterMetadata,
    NextChapterResponse,
    PreviousChapterResponse,
    TOCChapter,
    TableOfContentsResponse,
    CurrentChapterResponse,
    compute_is_locked,
)


# --- US1: NextChapterResponse contract ---


class TestNextChapterResponseContract:
    """Validate NextChapterResponse schema shape."""

    def test_next_chapter_response_with_chapter(self):
        """NextChapterResponse contains chapter with id/title/order/is_locked."""
        chapter = ChapterMetadata(
            id=uuid4(), title="Chapter 2", order=2, is_locked=False
        )
        response = NextChapterResponse(chapter=chapter)

        data = response.model_dump()
        assert "chapter" in data
        assert data["chapter"]["title"] == "Chapter 2"
        assert data["chapter"]["order"] == 2
        assert data["chapter"]["is_locked"] is False
        assert "id" in data["chapter"]
        assert data["message"] is None

    def test_next_chapter_response_null_chapter(self):
        """NextChapterResponse with null chapter (at last chapter)."""
        response = NextChapterResponse(chapter=None, message="No next chapter")

        data = response.model_dump()
        assert data["chapter"] is None
        assert data["message"] == "No next chapter"

    def test_next_chapter_response_has_required_fields(self):
        """NextChapterResponse schema has chapter field (required by contract)."""
        response = NextChapterResponse()
        data = response.model_dump()
        assert "chapter" in data
        assert "message" in data


# --- US2: PreviousChapterResponse contract ---


class TestPreviousChapterResponseContract:
    """Validate PreviousChapterResponse schema shape."""

    def test_previous_chapter_response_with_chapter(self):
        """PreviousChapterResponse contains chapter metadata."""
        chapter = ChapterMetadata(
            id=uuid4(), title="Chapter 1", order=1, is_locked=False
        )
        response = PreviousChapterResponse(chapter=chapter)

        data = response.model_dump()
        assert "chapter" in data
        assert data["chapter"]["title"] == "Chapter 1"
        assert data["chapter"]["order"] == 1
        assert data["message"] is None

    def test_previous_chapter_response_null_chapter(self):
        """PreviousChapterResponse with null chapter (at first chapter)."""
        response = PreviousChapterResponse(
            chapter=None, message="No previous chapter"
        )

        data = response.model_dump()
        assert data["chapter"] is None
        assert data["message"] == "No previous chapter"


# --- US3: TOC contract ---


class TestTOCContract:
    """Validate TOCChapter and TableOfContentsResponse shapes."""

    def test_toc_chapter_with_completion(self):
        """TOCChapter includes is_completed when authenticated."""
        chapter = TOCChapter(
            id=uuid4(),
            title="Intro",
            order=1,
            is_locked=False,
            is_completed=True,
        )
        data = chapter.model_dump()
        assert "is_completed" in data
        assert data["is_completed"] is True

    def test_toc_chapter_without_completion(self):
        """TOCChapter omits is_completed when None (unauthenticated)."""
        chapter = TOCChapter(
            id=uuid4(),
            title="Intro",
            order=1,
            is_locked=False,
            is_completed=None,
        )
        data = chapter.model_dump()
        assert "is_completed" not in data

    def test_toc_response_with_completed_count(self):
        """TableOfContentsResponse includes completed_count when authenticated."""
        ch_id = uuid4()
        response = TableOfContentsResponse(
            course_id=uuid4(),
            course_title="Python 101",
            chapters=[
                TOCChapter(
                    id=ch_id, title="Ch1", order=1,
                    is_locked=False, is_completed=True,
                )
            ],
            total_chapters=1,
            completed_count=1,
        )
        data = response.model_dump()
        assert "completed_count" in data
        assert data["completed_count"] == 1

    def test_toc_response_without_completed_count(self):
        """TableOfContentsResponse omits completed_count when None."""
        ch_id = uuid4()
        response = TableOfContentsResponse(
            course_id=uuid4(),
            course_title="Python 101",
            chapters=[
                TOCChapter(
                    id=ch_id, title="Ch1", order=1,
                    is_locked=False, is_completed=None,
                )
            ],
            total_chapters=1,
            completed_count=None,
        )
        data = response.model_dump()
        assert "completed_count" not in data

    def test_toc_response_has_required_fields(self):
        """TableOfContentsResponse has all required fields per contract."""
        response = TableOfContentsResponse(
            course_id=uuid4(),
            course_title="Test Course",
            chapters=[],
            total_chapters=0,
        )
        data = response.model_dump()
        assert "course_id" in data
        assert "course_title" in data
        assert "chapters" in data
        assert "total_chapters" in data


# --- US4: CurrentChapterResponse contract ---


class TestCurrentChapterResponseContract:
    """Validate CurrentChapterResponse schema shape."""

    def test_current_chapter_response_has_all_fields(self):
        """CurrentChapterResponse has course_id, course_title, current_chapter, last_accessed."""
        chapter = ChapterMetadata(
            id=uuid4(), title="Chapter 7", order=7, is_locked=False
        )
        now = datetime.now(timezone.utc)
        response = CurrentChapterResponse(
            course_id=uuid4(),
            course_title="Python 101",
            current_chapter=chapter,
            last_accessed=now,
        )
        data = response.model_dump()
        assert "course_id" in data
        assert "course_title" in data
        assert "current_chapter" in data
        assert "last_accessed" in data
        assert data["current_chapter"]["title"] == "Chapter 7"
        assert data["current_chapter"]["order"] == 7

    def test_current_chapter_response_chapter_has_metadata(self):
        """Current chapter includes id, title, order, is_locked."""
        chapter = ChapterMetadata(
            id=uuid4(), title="Locked Chapter", order=5, is_locked=True
        )
        response = CurrentChapterResponse(
            course_id=uuid4(),
            course_title="Test",
            current_chapter=chapter,
            last_accessed=datetime.now(timezone.utc),
        )
        data = response.model_dump()
        ch = data["current_chapter"]
        assert "id" in ch
        assert "title" in ch
        assert "order" in ch
        assert "is_locked" in ch
        assert ch["is_locked"] is True


# --- ChapterMetadata contract ---


class TestChapterMetadataContract:
    """Validate ChapterMetadata schema shape."""

    def test_chapter_metadata_required_fields(self):
        """ChapterMetadata has id, title, order, is_locked per contract."""
        ch = ChapterMetadata(
            id=uuid4(), title="Test", order=1, is_locked=False
        )
        data = ch.model_dump()
        assert set(data.keys()) == {"id", "title", "order", "is_locked"}

    def test_chapter_metadata_locked_premium(self):
        """ChapterMetadata correctly reports locked state."""
        ch = ChapterMetadata(
            id=uuid4(), title="Premium Ch", order=3, is_locked=True
        )
        assert ch.is_locked is True
