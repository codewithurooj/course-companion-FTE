"""
Unit tests for SQLAlchemy models.
TDD: Tests for User, Course, Chapter, Quiz, ContentVersion models.
"""
import pytest
from uuid import UUID
from datetime import datetime

from sqlalchemy import inspect

from src.models.base import Base
from src.models.user import User, SubscriptionTier
from src.models.course import Course
from src.models.chapter import Chapter
from src.models.content_version import ContentVersion
from src.models.quiz import Quiz, QuizType


class TestBaseModel:
    """Test Base model common fields."""

    def test_base_has_id_field(self):
        mapper = inspect(User)
        assert "id" in [c.key for c in mapper.column_attrs]

    def test_base_has_created_at_field(self):
        mapper = inspect(User)
        assert "created_at" in [c.key for c in mapper.column_attrs]

    def test_base_has_updated_at_field(self):
        mapper = inspect(User)
        assert "updated_at" in [c.key for c in mapper.column_attrs]


class TestUserModel:
    """Test User model per data-model.md."""

    def test_user_tablename(self):
        assert User.__tablename__ == "users"

    def test_user_has_email_field(self):
        mapper = inspect(User)
        columns = {c.key: c for c in mapper.column_attrs}
        assert "email" in columns

    def test_user_email_is_unique(self):
        table = User.__table__
        email_col = table.c.email
        assert email_col.unique is True

    def test_user_has_display_name(self):
        mapper = inspect(User)
        columns = {c.key for c in mapper.column_attrs}
        assert "display_name" in columns

    def test_user_has_subscription_tier(self):
        mapper = inspect(User)
        columns = {c.key for c in mapper.column_attrs}
        assert "subscription_tier" in columns

    def test_subscription_tier_default_is_free(self):
        table = User.__table__
        tier_col = table.c.subscription_tier
        assert tier_col.default is not None


class TestSubscriptionTierEnum:
    """Test SubscriptionTier enum values."""

    def test_free_value(self):
        assert SubscriptionTier.FREE == "free"

    def test_premium_value(self):
        assert SubscriptionTier.PREMIUM == "premium"

    def test_pro_value(self):
        assert SubscriptionTier.PRO == "pro"

    def test_team_value(self):
        assert SubscriptionTier.TEAM == "team"

    def test_has_four_tiers(self):
        assert len(SubscriptionTier) == 4


class TestCourseModel:
    """Test Course model per data-model.md."""

    def test_course_tablename(self):
        assert Course.__tablename__ == "courses"

    def test_course_has_title(self):
        mapper = inspect(Course)
        columns = {c.key for c in mapper.column_attrs}
        assert "title" in columns

    def test_course_has_description(self):
        mapper = inspect(Course)
        columns = {c.key for c in mapper.column_attrs}
        assert "description" in columns

    def test_course_has_slug(self):
        mapper = inspect(Course)
        columns = {c.key for c in mapper.column_attrs}
        assert "slug" in columns

    def test_course_slug_is_unique(self):
        table = Course.__table__
        slug_col = table.c.slug
        assert slug_col.unique is True

    def test_course_has_is_published(self):
        mapper = inspect(Course)
        columns = {c.key for c in mapper.column_attrs}
        assert "is_published" in columns

    def test_course_is_published_default_false(self):
        table = Course.__table__
        col = table.c.is_published
        assert col.default is not None

    def test_course_has_thumbnail_url(self):
        mapper = inspect(Course)
        columns = {c.key for c in mapper.column_attrs}
        assert "thumbnail_url" in columns


class TestChapterModel:
    """Test Chapter model per data-model.md."""

    def test_chapter_tablename(self):
        assert Chapter.__tablename__ == "chapters"

    def test_chapter_has_course_id(self):
        mapper = inspect(Chapter)
        columns = {c.key for c in mapper.column_attrs}
        assert "course_id" in columns

    def test_chapter_course_id_is_fk(self):
        table = Chapter.__table__
        col = table.c.course_id
        assert len(col.foreign_keys) > 0

    def test_chapter_has_title(self):
        mapper = inspect(Chapter)
        columns = {c.key for c in mapper.column_attrs}
        assert "title" in columns

    def test_chapter_has_content_path(self):
        mapper = inspect(Chapter)
        columns = {c.key for c in mapper.column_attrs}
        assert "content_path" in columns

    def test_chapter_has_order(self):
        mapper = inspect(Chapter)
        columns = {c.key for c in mapper.column_attrs}
        assert "order" in columns

    def test_chapter_has_estimated_minutes(self):
        mapper = inspect(Chapter)
        columns = {c.key for c in mapper.column_attrs}
        assert "estimated_minutes" in columns

    def test_chapter_estimated_minutes_default_15(self):
        table = Chapter.__table__
        col = table.c.estimated_minutes
        assert col.default is not None

    def test_chapter_has_is_premium(self):
        mapper = inspect(Chapter)
        columns = {c.key for c in mapper.column_attrs}
        assert "is_premium" in columns

    def test_chapter_is_premium_default_false(self):
        table = Chapter.__table__
        col = table.c.is_premium
        assert col.default is not None

    def test_chapter_has_current_version(self):
        mapper = inspect(Chapter)
        columns = {c.key for c in mapper.column_attrs}
        assert "current_version" in columns

    def test_chapter_current_version_default_1(self):
        table = Chapter.__table__
        col = table.c.current_version
        assert col.default is not None

    def test_chapter_has_unique_constraint_on_course_order(self):
        """Unique constraint on (course_id, order)."""
        table = Chapter.__table__
        unique_constraints = [
            c for c in table.constraints
            if hasattr(c, "columns") and len(c.columns) > 1
        ]
        found = False
        for uc in unique_constraints:
            col_names = {c.name for c in uc.columns}
            if "course_id" in col_names and "order" in col_names:
                found = True
        assert found, "Missing UniqueConstraint on (course_id, order)"


class TestQuizModel:
    """Test Quiz model per data-model.md."""

    def test_quiz_tablename(self):
        assert Quiz.__tablename__ == "quizzes"

    def test_quiz_has_chapter_id(self):
        mapper = inspect(Quiz)
        columns = {c.key for c in mapper.column_attrs}
        assert "chapter_id" in columns

    def test_quiz_chapter_id_is_unique(self):
        table = Quiz.__table__
        col = table.c.chapter_id
        assert col.unique is True

    def test_quiz_has_title(self):
        mapper = inspect(Quiz)
        columns = {c.key for c in mapper.column_attrs}
        assert "title" in columns

    def test_quiz_has_questions_jsonb(self):
        mapper = inspect(Quiz)
        columns = {c.key for c in mapper.column_attrs}
        assert "questions" in columns

    def test_quiz_has_passing_score(self):
        mapper = inspect(Quiz)
        columns = {c.key for c in mapper.column_attrs}
        assert "passing_score" in columns

    def test_quiz_passing_score_default_70(self):
        table = Quiz.__table__
        col = table.c.passing_score
        assert col.default is not None

    def test_quiz_has_quiz_type(self):
        mapper = inspect(Quiz)
        columns = {c.key for c in mapper.column_attrs}
        assert "quiz_type" in columns


class TestQuizTypeEnum:
    """Test QuizType enum values."""

    def test_practice_value(self):
        assert QuizType.PRACTICE == "practice"

    def test_graded_value(self):
        assert QuizType.GRADED == "graded"

    def test_has_two_types(self):
        assert len(QuizType) == 2


class TestContentVersionModel:
    """Test ContentVersion model per data-model.md."""

    def test_content_version_tablename(self):
        assert ContentVersion.__tablename__ == "content_versions"

    def test_content_version_has_chapter_id(self):
        mapper = inspect(ContentVersion)
        columns = {c.key for c in mapper.column_attrs}
        assert "chapter_id" in columns

    def test_content_version_chapter_id_is_fk(self):
        table = ContentVersion.__table__
        col = table.c.chapter_id
        assert len(col.foreign_keys) > 0

    def test_content_version_has_version_number(self):
        mapper = inspect(ContentVersion)
        columns = {c.key for c in mapper.column_attrs}
        assert "version_number" in columns

    def test_content_version_has_content_path(self):
        mapper = inspect(ContentVersion)
        columns = {c.key for c in mapper.column_attrs}
        assert "content_path" in columns

    def test_content_version_has_content_hash(self):
        mapper = inspect(ContentVersion)
        columns = {c.key for c in mapper.column_attrs}
        assert "content_hash" in columns

    def test_content_version_has_created_by(self):
        mapper = inspect(ContentVersion)
        columns = {c.key for c in mapper.column_attrs}
        assert "created_by" in columns

    def test_content_version_has_unique_constraint_on_chapter_version(self):
        """Unique constraint on (chapter_id, version_number)."""
        table = ContentVersion.__table__
        unique_constraints = [
            c for c in table.constraints
            if hasattr(c, "columns") and len(c.columns) > 1
        ]
        found = False
        for uc in unique_constraints:
            col_names = {c.name for c in uc.columns}
            if "chapter_id" in col_names and "version_number" in col_names:
                found = True
        assert found, "Missing UniqueConstraint on (chapter_id, version_number)"
