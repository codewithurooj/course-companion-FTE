"""
Unit tests for UserPosition model.
Validates model structure and constraints.
"""
import pytest
from uuid import uuid4

from src.models.user_position import UserPosition
from src.models.base import Base


class TestUserPositionModel:
    """Unit tests for UserPosition model structure."""

    def test_tablename(self):
        """UserPosition uses 'user_positions' table."""
        assert UserPosition.__tablename__ == "user_positions"

    def test_inherits_from_base(self):
        """UserPosition inherits from Base (has id, created_at, updated_at)."""
        assert issubclass(UserPosition, Base)

    def test_has_required_columns(self):
        """UserPosition has user_id, course_id, current_chapter_id, last_accessed."""
        columns = UserPosition.__table__.columns
        column_names = {col.name for col in columns}
        assert "user_id" in column_names
        assert "course_id" in column_names
        assert "current_chapter_id" in column_names
        assert "last_accessed" in column_names
        assert "id" in column_names
        assert "created_at" in column_names
        assert "updated_at" in column_names

    def test_current_chapter_id_is_nullable(self):
        """current_chapter_id is nullable (for ON DELETE SET NULL)."""
        col = UserPosition.__table__.columns["current_chapter_id"]
        assert col.nullable is True

    def test_user_id_is_not_nullable(self):
        """user_id is required."""
        col = UserPosition.__table__.columns["user_id"]
        assert col.nullable is False

    def test_course_id_is_not_nullable(self):
        """course_id is required."""
        col = UserPosition.__table__.columns["course_id"]
        assert col.nullable is False

    def test_unique_constraint_user_course(self):
        """UserPosition has unique constraint on (user_id, course_id)."""
        constraints = UserPosition.__table__.constraints
        unique_names = {
            c.name for c in constraints if hasattr(c, "columns")
        }
        assert "uq_user_course_position" in unique_names

    def test_foreign_key_course_id(self):
        """course_id has FK to courses.id with CASCADE delete."""
        col = UserPosition.__table__.columns["course_id"]
        fks = list(col.foreign_keys)
        assert len(fks) == 1
        fk = fks[0]
        assert fk.column.table.name == "courses"
        assert fk.ondelete == "CASCADE"

    def test_foreign_key_chapter_id_set_null(self):
        """current_chapter_id has FK to chapters.id with SET NULL delete."""
        col = UserPosition.__table__.columns["current_chapter_id"]
        fks = list(col.foreign_keys)
        assert len(fks) == 1
        fk = fks[0]
        assert fk.column.table.name == "chapters"
        assert fk.ondelete == "SET NULL"

    def test_user_id_is_indexed(self):
        """user_id column is indexed for fast lookup."""
        col = UserPosition.__table__.columns["user_id"]
        assert col.index is True
