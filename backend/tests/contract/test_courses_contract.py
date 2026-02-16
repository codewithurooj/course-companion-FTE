"""
Contract tests for Course API schemas.
Verify response schemas match OpenAPI contract.
TDD RED PHASE: These tests MUST fail initially.
"""
import pytest
from uuid import uuid4
from datetime import datetime, timezone

from pydantic import ValidationError

from src.schemas.course import (
    CourseListItem,
    CourseDetail,
    CoursesListResponse,
    ChapterPreview,
    PaginationMeta,
)


class TestCourseListItemContract:
    """Verify CourseListItem matches OpenAPI contract."""

    def test_requires_id(self):
        """id is required per contract."""
        with pytest.raises(ValidationError):
            CourseListItem(
                title="Test",
                slug="test",
                chapter_count=0,
                total_duration_minutes=0,
                free_chapter_count=0,
            )

    def test_requires_title(self):
        """title is required per contract."""
        with pytest.raises(ValidationError):
            CourseListItem(
                id=uuid4(),
                slug="test",
                chapter_count=0,
                total_duration_minutes=0,
                free_chapter_count=0,
            )

    def test_requires_slug(self):
        """slug is required per contract."""
        with pytest.raises(ValidationError):
            CourseListItem(
                id=uuid4(),
                title="Test",
                chapter_count=0,
                total_duration_minutes=0,
                free_chapter_count=0,
            )

    def test_requires_chapter_count(self):
        """chapter_count is required per contract."""
        with pytest.raises(ValidationError):
            CourseListItem(
                id=uuid4(),
                title="Test",
                slug="test",
                total_duration_minutes=0,
                free_chapter_count=0,
            )

    def test_requires_total_duration_minutes(self):
        """total_duration_minutes is required per contract."""
        with pytest.raises(ValidationError):
            CourseListItem(
                id=uuid4(),
                title="Test",
                slug="test",
                chapter_count=0,
                free_chapter_count=0,
            )

    def test_requires_free_chapter_count(self):
        """free_chapter_count is required per contract."""
        with pytest.raises(ValidationError):
            CourseListItem(
                id=uuid4(),
                title="Test",
                slug="test",
                chapter_count=0,
                total_duration_minutes=0,
            )

    def test_valid_course_list_item(self):
        """Valid CourseListItem with all required fields."""
        course = CourseListItem(
            id=uuid4(),
            title="Python Basics",
            slug="python-basics",
            chapter_count=10,
            total_duration_minutes=120,
            free_chapter_count=3,
        )
        assert course.title == "Python Basics"
        assert course.chapter_count == 10

    def test_optional_description(self):
        """description is optional per contract."""
        course = CourseListItem(
            id=uuid4(),
            title="Test",
            slug="test",
            chapter_count=0,
            total_duration_minutes=0,
            free_chapter_count=0,
            description="A test course",
        )
        assert course.description == "A test course"

    def test_optional_thumbnail_url(self):
        """thumbnail_url is optional per contract."""
        course = CourseListItem(
            id=uuid4(),
            title="Test",
            slug="test",
            chapter_count=0,
            total_duration_minutes=0,
            free_chapter_count=0,
            thumbnail_url="https://example.com/thumb.jpg",
        )
        assert course.thumbnail_url == "https://example.com/thumb.jpg"


class TestCoursesListResponseContract:
    """Verify CoursesListResponse matches OpenAPI contract."""

    def test_requires_courses_array(self):
        """courses array is required per contract."""
        with pytest.raises(ValidationError):
            CoursesListResponse(
                pagination=PaginationMeta(offset=0, limit=20, total=0, has_more=False)
            )

    def test_requires_pagination(self):
        """pagination is required per contract."""
        with pytest.raises(ValidationError):
            CoursesListResponse(courses=[])

    def test_valid_empty_response(self):
        """Valid response with empty courses list."""
        response = CoursesListResponse(
            courses=[],
            pagination=PaginationMeta(offset=0, limit=20, total=0, has_more=False),
        )
        assert len(response.courses) == 0
        assert response.pagination.total == 0
        assert response.pagination.has_more is False

    def test_valid_response_with_courses(self):
        """Valid response with courses."""
        course = CourseListItem(
            id=uuid4(),
            title="Test Course",
            slug="test-course",
            chapter_count=5,
            total_duration_minutes=60,
            free_chapter_count=2,
        )
        response = CoursesListResponse(
            courses=[course],
            pagination=PaginationMeta(offset=0, limit=20, total=1, has_more=False),
        )
        assert len(response.courses) == 1
        assert response.pagination.total == 1


class TestCourseDetailContract:
    """Verify CourseDetail extends CourseListItem per OpenAPI contract (US2)."""

    def test_course_detail_extends_course_list_item(self):
        """CourseDetail has all CourseListItem fields."""
        from datetime import datetime, timezone

        detail = CourseDetail(
            id=uuid4(),
            title="Test",
            slug="test",
            chapter_count=0,
            total_duration_minutes=0,
            free_chapter_count=0,
            is_published=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            chapters=[],
        )
        # Inherited fields
        assert hasattr(detail, "id")
        assert hasattr(detail, "title")
        assert hasattr(detail, "slug")
        assert hasattr(detail, "chapter_count")
        assert hasattr(detail, "total_duration_minutes")
        assert hasattr(detail, "free_chapter_count")

    def test_course_detail_requires_is_published(self):
        """is_published is required per contract."""
        with pytest.raises(ValidationError):
            CourseDetail(
                id=uuid4(),
                title="Test",
                slug="test",
                chapter_count=0,
                total_duration_minutes=0,
                free_chapter_count=0,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
                chapters=[],
            )

    def test_course_detail_requires_created_at(self):
        """created_at is required per contract."""
        with pytest.raises(ValidationError):
            CourseDetail(
                id=uuid4(),
                title="Test",
                slug="test",
                chapter_count=0,
                total_duration_minutes=0,
                free_chapter_count=0,
                is_published=True,
                updated_at=datetime.now(timezone.utc),
                chapters=[],
            )

    def test_course_detail_requires_updated_at(self):
        """updated_at is required per contract."""
        with pytest.raises(ValidationError):
            CourseDetail(
                id=uuid4(),
                title="Test",
                slug="test",
                chapter_count=0,
                total_duration_minutes=0,
                free_chapter_count=0,
                is_published=True,
                created_at=datetime.now(timezone.utc),
                chapters=[],
            )

    def test_course_detail_requires_chapters_array(self):
        """chapters array is required per contract."""
        with pytest.raises(ValidationError):
            CourseDetail(
                id=uuid4(),
                title="Test",
                slug="test",
                chapter_count=0,
                total_duration_minutes=0,
                free_chapter_count=0,
                is_published=True,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
            )

    def test_course_detail_chapters_are_chapter_previews(self):
        """chapters array contains ChapterPreview items."""
        chapter = ChapterPreview(
            id=uuid4(),
            title="Chapter 1",
            order=1,
            estimated_minutes=15,
            is_premium=False,
        )
        detail = CourseDetail(
            id=uuid4(),
            title="Test",
            slug="test",
            chapter_count=1,
            total_duration_minutes=15,
            free_chapter_count=1,
            is_published=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            chapters=[chapter],
        )
        assert len(detail.chapters) == 1
        assert detail.chapters[0].title == "Chapter 1"


class TestChapterPreviewContract:
    """Verify ChapterPreview schema per OpenAPI contract."""

    def test_chapter_preview_requires_id(self):
        """id is required per contract."""
        with pytest.raises(ValidationError):
            ChapterPreview(
                title="Test",
                order=1,
                estimated_minutes=15,
                is_premium=False,
            )

    def test_chapter_preview_requires_title(self):
        """title is required per contract."""
        with pytest.raises(ValidationError):
            ChapterPreview(
                id=uuid4(),
                order=1,
                estimated_minutes=15,
                is_premium=False,
            )

    def test_chapter_preview_requires_order(self):
        """order is required per contract."""
        with pytest.raises(ValidationError):
            ChapterPreview(
                id=uuid4(),
                title="Test",
                estimated_minutes=15,
                is_premium=False,
            )

    def test_chapter_preview_requires_estimated_minutes(self):
        """estimated_minutes is required per contract."""
        with pytest.raises(ValidationError):
            ChapterPreview(
                id=uuid4(),
                title="Test",
                order=1,
                is_premium=False,
            )

    def test_chapter_preview_requires_is_premium(self):
        """is_premium is required per contract."""
        with pytest.raises(ValidationError):
            ChapterPreview(
                id=uuid4(),
                title="Test",
                order=1,
                estimated_minutes=15,
            )

    def test_valid_chapter_preview(self):
        """Valid ChapterPreview with all required fields."""
        preview = ChapterPreview(
            id=uuid4(),
            title="Introduction",
            order=1,
            estimated_minutes=10,
            is_premium=False,
        )
        assert preview.title == "Introduction"
        assert preview.order == 1
        assert preview.is_premium is False


class TestPaginationMetaContract:
    """Verify PaginationMeta matches OpenAPI contract."""

    def test_requires_offset(self):
        """offset is required per contract."""
        with pytest.raises(ValidationError):
            PaginationMeta(limit=20, total=0, has_more=False)

    def test_requires_limit(self):
        """limit is required per contract."""
        with pytest.raises(ValidationError):
            PaginationMeta(offset=0, total=0, has_more=False)

    def test_requires_total(self):
        """total is required per contract."""
        with pytest.raises(ValidationError):
            PaginationMeta(offset=0, limit=20, has_more=False)

    def test_requires_has_more(self):
        """has_more is required per contract."""
        with pytest.raises(ValidationError):
            PaginationMeta(offset=0, limit=20, total=0)

    def test_offset_minimum_zero(self):
        """offset must be >= 0 per contract."""
        with pytest.raises(ValidationError):
            PaginationMeta(offset=-1, limit=20, total=0, has_more=False)

    def test_limit_minimum_one(self):
        """limit must be >= 1 per contract."""
        with pytest.raises(ValidationError):
            PaginationMeta(offset=0, limit=0, total=0, has_more=False)

    def test_valid_pagination(self):
        """Valid pagination meta."""
        pagination = PaginationMeta(offset=0, limit=20, total=100, has_more=True)
        assert pagination.offset == 0
        assert pagination.limit == 20
        assert pagination.total == 100
        assert pagination.has_more is True
