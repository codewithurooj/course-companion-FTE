"""002 content management - add thumbnail_url, is_premium, current_version, content_versions table

Revision ID: 002_content_management
Revises:
Create Date: 2026-02-05

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '002_content_management'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add thumbnail_url to courses table
    op.add_column(
        'courses',
        sa.Column('thumbnail_url', sa.String(500), nullable=True)
    )

    # Add partial index on courses.is_published for faster filtering
    op.create_index(
        'ix_courses_is_published_partial',
        'courses',
        ['is_published'],
        postgresql_where=sa.text('is_published = true')
    )

    # Rename is_free to is_premium in chapters (invert logic)
    # First add the new column
    op.add_column(
        'chapters',
        sa.Column('is_premium', sa.Boolean(), nullable=True)
    )
    # Set is_premium = NOT is_free
    op.execute('UPDATE chapters SET is_premium = NOT is_free')
    # Make it not nullable with default
    op.alter_column('chapters', 'is_premium', nullable=False, server_default='false')
    # Drop the old column
    op.drop_column('chapters', 'is_free')

    # Add current_version to chapters
    op.add_column(
        'chapters',
        sa.Column('current_version', sa.Integer(), nullable=True)
    )
    op.execute('UPDATE chapters SET current_version = 1')
    op.alter_column('chapters', 'current_version', nullable=False, server_default='1')

    # Create content_versions table
    op.create_table(
        'content_versions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('chapter_id', postgresql.UUID(as_uuid=True),
                  sa.ForeignKey('chapters.id', ondelete='CASCADE'), nullable=False),
        sa.Column('version_number', sa.Integer(), nullable=False),
        sa.Column('content_path', sa.String(500), nullable=False),
        sa.Column('content_hash', sa.String(64), nullable=True),
        sa.Column('created_by', sa.String(255), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.UniqueConstraint('chapter_id', 'version_number', name='uq_chapter_version'),
    )

    # Add index on content_versions.chapter_id
    op.create_index(
        'ix_content_versions_chapter_id',
        'content_versions',
        ['chapter_id']
    )


def downgrade() -> None:
    # Drop content_versions table
    op.drop_index('ix_content_versions_chapter_id', table_name='content_versions')
    op.drop_table('content_versions')

    # Remove current_version from chapters
    op.drop_column('chapters', 'current_version')

    # Revert is_premium back to is_free
    op.add_column(
        'chapters',
        sa.Column('is_free', sa.Boolean(), nullable=True)
    )
    op.execute('UPDATE chapters SET is_free = NOT is_premium')
    op.alter_column('chapters', 'is_free', nullable=False, server_default='false')
    op.drop_column('chapters', 'is_premium')

    # Remove thumbnail_url from courses
    op.drop_index('ix_courses_is_published_partial', table_name='courses')
    op.drop_column('courses', 'thumbnail_url')
