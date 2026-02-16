"""005b progress tracking - create streaks table

Revision ID: 005b_create_streaks
Revises: 005a_create_progress
Create Date: 2026-02-07

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '005b_create_streaks'
down_revision: Union[str, None] = '005a_create_progress'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'streaks',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), unique=True,
                  nullable=False),
        sa.Column('current_streak', sa.Integer(), nullable=False,
                  server_default='0'),
        sa.Column('longest_streak', sa.Integer(), nullable=False,
                  server_default='0'),
        sa.Column('last_activity_date', sa.Date(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True),
                  server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True),
                  server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    )

    op.create_index('ix_streaks_user_id', 'streaks', ['user_id'], unique=True)


def downgrade() -> None:
    op.drop_index('ix_streaks_user_id', table_name='streaks')
    op.drop_table('streaks')
