"""
Contract tests for Chapter API schemas.
Verify response schemas match OpenAPI contract.
TDD RED PHASE: These tests define the contract.
"""
import pytest
from uuid import uuid4

from pydantic import ValidationError

from src.schemas.chapter import (
    ChapterListItem,
    ChapterContent,
    ChapterListResponse,
    ContentVersionInfo,
)


class TestChapterContentContract:
    """Verify ChapterContent matches OpenAPI contract (US3)."""

    def test_requires_id(self):
        """id is required per contract."""
        with pytest.raises(ValidationError):
            ChapterContent(
                title="Test",
                content="# Content",
                content_type="text/markdown",
                order=1,
                estimated_minutes=15,
                is_premium=False,
                version=1,
            )

    def test_requires_title(self):
        """title is required per contract."""
        with pytest.raises(ValidationError):
            ChapterContent(
                id=uuid4(),
                content="# Content",
                content_type="text/markdown",
                order=1,
                estimated_minutes=15,
                is_premium=False,
                version=1,
            )

    def test_requires_content(self):
        """content is required per contract."""
        with pytest.raises(ValidationError):
            ChapterContent(
                id=uuid4(),
                title="Test",
                content_type="text/markdown",
                order=1,
                estimated_minutes=15,
                is_premium=False,
                version=1,
            )

    def test_requires_content_type(self):
        """content_type is required per contract."""
        with pytest.raises(ValidationError):
            ChapterContent(
                id=uuid4(),
                title="Test",
                content="# Content",
                order=1,
                estimated_minutes=15,
                is_premium=False,
                version=1,
            )

    def test_requires_order(self):
        """order is required per contract."""
        with pytest.raises(ValidationError):
            ChapterContent(
                id=uuid4(),
                title="Test",
                content="# Content",
                content_type="text/markdown",
                estimated_minutes=15,
                is_premium=False,
                version=1,
            )

    def test_requires_estimated_minutes(self):
        """estimated_minutes is required per contract."""
        with pytest.raises(ValidationError):
            ChapterContent(
                id=uuid4(),
                title="Test",
                content="# Content",
                content_type="text/markdown",
                order=1,
                is_premium=False,
                version=1,
            )

    def test_requires_is_premium(self):
        """is_premium is required per contract."""
        with pytest.raises(ValidationError):
            ChapterContent(
                id=uuid4(),
                title="Test",
                content="# Content",
                content_type="text/markdown",
                order=1,
                estimated_minutes=15,
                version=1,
            )

    def test_requires_version(self):
        """version is required per contract."""
        with pytest.raises(ValidationError):
            ChapterContent(
                id=uuid4(),
                title="Test",
                content="# Content",
                content_type="text/markdown",
                order=1,
                estimated_minutes=15,
                is_premium=False,
            )

    def test_valid_chapter_content(self):
        """Valid ChapterContent with all required fields."""
        content = ChapterContent(
            id=uuid4(),
            title="Introduction to Python",
            content="# Introduction\n\nWelcome to Python!",
            content_type="text/markdown",
            order=1,
            estimated_minutes=15,
            is_premium=False,
            version=1,
        )
        assert content.title == "Introduction to Python"
        assert content.content_type == "text/markdown"
        assert content.version == 1

    def test_preserves_markdown_content(self):
        """Content field preserves markdown formatting."""
        markdown = """# Chapter Title

## Section 1

Here is some text with **bold** and *italic*.

```python
def hello():
    print("Hello, World!")
```

- Item 1
- Item 2
"""
        content = ChapterContent(
            id=uuid4(),
            title="Test",
            content=markdown,
            content_type="text/markdown",
            order=1,
            estimated_minutes=10,
            is_premium=False,
            version=1,
        )
        assert content.content == markdown
        assert "```python" in content.content


class TestChapterListItemContract:
    """Verify ChapterListItem matches OpenAPI contract (US4)."""

    def test_extends_chapter_preview_with_current_version(self):
        """ChapterListItem includes current_version field."""
        item = ChapterListItem(
            id=uuid4(),
            title="Test Chapter",
            order=1,
            estimated_minutes=15,
            is_premium=False,
            current_version=1,
        )
        assert item.current_version == 1

    def test_requires_current_version(self):
        """current_version is required per contract."""
        with pytest.raises(ValidationError):
            ChapterListItem(
                id=uuid4(),
                title="Test",
                order=1,
                estimated_minutes=15,
                is_premium=False,
            )


class TestChapterListResponseContract:
    """Verify ChapterListResponse matches OpenAPI contract (US4)."""

    def test_requires_course_id(self):
        """course_id is required per contract."""
        with pytest.raises(ValidationError):
            ChapterListResponse(
                course_title="Test Course",
                chapters=[],
            )

    def test_requires_course_title(self):
        """course_title is required per contract."""
        with pytest.raises(ValidationError):
            ChapterListResponse(
                course_id=uuid4(),
                chapters=[],
            )

    def test_requires_chapters_array(self):
        """chapters array is required per contract."""
        with pytest.raises(ValidationError):
            ChapterListResponse(
                course_id=uuid4(),
                course_title="Test Course",
            )

    def test_valid_chapter_list_response(self):
        """Valid ChapterListResponse."""
        chapter = ChapterListItem(
            id=uuid4(),
            title="Chapter 1",
            order=1,
            estimated_minutes=15,
            is_premium=False,
            current_version=1,
        )
        response = ChapterListResponse(
            course_id=uuid4(),
            course_title="Test Course",
            chapters=[chapter],
        )
        assert len(response.chapters) == 1
        assert response.chapters[0].current_version == 1
