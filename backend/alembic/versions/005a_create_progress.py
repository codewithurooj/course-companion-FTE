"""005a progress tracking - create progress table

Revision ID: 005a_create_progress
Revises: 004_quiz_attempts
Create Date: 2026-02-07

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '005a_create_progress'
down_revision: Union[str, None] = '004_quiz_attempts'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create progress status enum
    progress_status = postgresql.ENUM(
        'not_started', 'in_progress', 'completed',
        name='progressstatus',
        create_type=True,
    )
    progress_status.create(op.get_bind(), checkfirst=True)

    op.create_table(
        'progress',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('chapter_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('status', progress_status, nullable=False,
                  server_default='not_started'),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_accessed', sa.DateTime(timezone=True),
                  server_default=sa.func.now()),
        sa.Column('created_at', sa.DateTime(timezone=True),
                  server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True),
                  server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['chapter_id'], ['chapters.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('user_id', 'chapter_id', name='uq_progress_user_chapter'),
    )

    op.create_index('ix_progress_user_id', 'progress', ['user_id'])
    op.create_index('ix_progress_chapter_id', 'progress', ['chapter_id'])
    op.create_index('ix_progress_user_chapter', 'progress',
                    ['user_id', 'chapter_id'])


def downgrade() -> None:
    op.drop_index('ix_progress_user_chapter', table_name='progress')
    op.drop_index('ix_progress_chapter_id', table_name='progress')
    op.drop_index('ix_progress_user_id', table_name='progress')
    op.drop_table('progress')
    sa.Enum(name='progressstatus').drop(op.get_bind(), checkfirst=True)
