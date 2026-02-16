"""005c progress tracking - create achievements and user_achievements tables

Revision ID: 005c_create_achievements
Revises: 005b_create_streaks
Create Date: 2026-02-07

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '005c_create_achievements'
down_revision: Union[str, None] = '005b_create_streaks'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Predefined achievements to seed
SEED_ACHIEVEMENTS = [
    {
        "id": "first_steps",
        "name": "First Steps",
        "description": "Complete your first chapter",
        "icon": "footprints",
        "condition_type": "first_chapter_completed",
        "condition_threshold": 1,
    },
    {
        "id": "bookworm",
        "name": "Bookworm",
        "description": "Complete 10 chapters",
        "icon": "books",
        "condition_type": "first_chapter_completed",
        "condition_threshold": 10,
    },
    {
        "id": "course_complete",
        "name": "Course Complete",
        "description": "Complete all chapters in a course",
        "icon": "trophy",
        "condition_type": "course_completed",
        "condition_threshold": 1,
    },
    {
        "id": "quiz_whiz",
        "name": "Quiz Whiz",
        "description": "Pass your first quiz",
        "icon": "brain",
        "condition_type": "quiz_passed",
        "condition_threshold": 1,
    },
    {
        "id": "perfectionist",
        "name": "Perfectionist",
        "description": "Score 100% on any quiz",
        "icon": "star",
        "condition_type": "perfect_score",
        "condition_threshold": 1,
    },
    {
        "id": "streak_3",
        "name": "Three Day Streak",
        "description": "Study for 3 consecutive days",
        "icon": "fire",
        "condition_type": "streak_milestone",
        "condition_threshold": 3,
    },
    {
        "id": "streak_7",
        "name": "Week Warrior",
        "description": "Study for 7 consecutive days",
        "icon": "fire",
        "condition_type": "streak_milestone",
        "condition_threshold": 7,
    },
    {
        "id": "streak_30",
        "name": "Monthly Master",
        "description": "Study for 30 consecutive days",
        "icon": "fire",
        "condition_type": "streak_milestone",
        "condition_threshold": 30,
    },
]


def upgrade() -> None:
    # Create condition type enum
    condition_type = postgresql.ENUM(
        'first_chapter_completed', 'course_completed',
        'streak_milestone', 'quiz_passed', 'perfect_score',
        name='achievementconditiontype',
        create_type=True,
    )
    condition_type.create(op.get_bind(), checkfirst=True)

    # Achievements catalog table
    achievements_table = op.create_table(
        'achievements',
        sa.Column('id', sa.String(50), primary_key=True),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('description', sa.String(500), nullable=False),
        sa.Column('icon', sa.String(100), nullable=True),
        sa.Column('condition_type', condition_type, nullable=False),
        sa.Column('condition_threshold', sa.Integer(), nullable=False,
                  server_default='1'),
        sa.Column('created_at', sa.DateTime(timezone=True),
                  server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True),
                  server_default=sa.func.now()),
    )

    # Seed predefined achievements
    op.bulk_insert(achievements_table, SEED_ACHIEVEMENTS)

    # User achievements join table
    op.create_table(
        'user_achievements',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('achievement_id', sa.String(50), nullable=False),
        sa.Column('earned_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column('created_at', sa.DateTime(timezone=True),
                  server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True),
                  server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['achievement_id'], ['achievements.id'],
                                ondelete='CASCADE'),
        sa.UniqueConstraint('user_id', 'achievement_id',
                            name='uq_user_achievement'),
    )

    op.create_index('ix_user_achievements_user_id', 'user_achievements',
                    ['user_id'])


def downgrade() -> None:
    op.drop_index('ix_user_achievements_user_id', table_name='user_achievements')
    op.drop_table('user_achievements')
    op.drop_table('achievements')
    sa.Enum(name='achievementconditiontype').drop(op.get_bind(), checkfirst=True)
