"""003 chapter navigation - create user_positions table

Revision ID: 003_chapter_navigation
Revises: 002_content_management
Create Date: 2026-02-05

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '003_chapter_navigation'
down_revision: Union[str, None] = '002_content_management'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'user_positions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('course_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('current_chapter_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('last_accessed', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['course_id'], ['courses.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['current_chapter_id'], ['chapters.id'], ondelete='SET NULL'),
        sa.UniqueConstraint('user_id', 'course_id', name='uq_user_course_position'),
    )
    op.create_index('ix_user_positions_user_id', 'user_positions', ['user_id'])
    op.create_index('ix_user_positions_course_id', 'user_positions', ['course_id'])


def downgrade() -> None:
    op.drop_index('ix_user_positions_course_id', table_name='user_positions')
    op.drop_index('ix_user_positions_user_id', table_name='user_positions')
    op.drop_table('user_positions')
