"""006 search and access control - add search columns and GIN index

Revision ID: 006_search_access
Revises: 005c_create_achievements
Create Date: 2026-02-08

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '006_search_access'
down_revision: Union[str, None] = '005c_create_achievements'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add searchable_content TEXT column
    op.add_column(
        'chapters',
        sa.Column('searchable_content', sa.Text(), nullable=True),
    )

    # Add search_vector tsvector column
    op.execute(
        "ALTER TABLE chapters ADD COLUMN search_vector tsvector"
    )

    # Create GIN index on search_vector
    op.execute(
        "CREATE INDEX ix_chapters_search_vector ON chapters USING GIN (search_vector)"
    )

    # Create trigger function to auto-update search_vector
    op.execute("""
        CREATE OR REPLACE FUNCTION chapters_search_vector_update() RETURNS trigger AS $$
        BEGIN
            NEW.search_vector :=
                setweight(to_tsvector('english', COALESCE(NEW.title, '')), 'A') ||
                setweight(to_tsvector('english', COALESCE(NEW.searchable_content, '')), 'B');
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)

    # Create trigger
    op.execute("""
        CREATE TRIGGER chapters_search_vector_trigger
            BEFORE INSERT OR UPDATE OF title, searchable_content
            ON chapters
            FOR EACH ROW
            EXECUTE FUNCTION chapters_search_vector_update();
    """)

    # Add content_type column for US4 content type filtering
    op.add_column(
        'chapters',
        sa.Column(
            'content_type',
            sa.String(50),
            nullable=True,
            server_default='text',
        ),
    )


def downgrade() -> None:
    op.drop_column('chapters', 'content_type')
    op.execute("DROP TRIGGER IF EXISTS chapters_search_vector_trigger ON chapters")
    op.execute("DROP FUNCTION IF EXISTS chapters_search_vector_update()")
    op.execute("DROP INDEX IF EXISTS ix_chapters_search_vector")
    op.execute("ALTER TABLE chapters DROP COLUMN IF EXISTS search_vector")
    op.drop_column('chapters', 'searchable_content')
