"""009 create assessment_logs table

Revision ID: 009_assessment_logs
Revises: 006_search_access
Create Date: 2026-02-15
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = "009_assessment_logs"
down_revision = "006_search_access"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "assessment_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("question_hash", sa.String(64), nullable=False),
        sa.Column("input_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("output_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("estimated_cost", sa.Numeric(10, 6), nullable=False, server_default="0"),
        sa.Column("model_used", sa.String(50), nullable=False, server_default="claude-sonnet"),
        sa.Column("evaluation_method", sa.String(30), nullable=False),
        sa.Column("score", sa.Integer(), nullable=True),
        sa.Column("max_points", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_assessment_logs_user_id", "assessment_logs", ["user_id"])
    op.create_index("ix_assessment_logs_user_date", "assessment_logs", ["user_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_assessment_logs_user_date", table_name="assessment_logs")
    op.drop_index("ix_assessment_logs_user_id", table_name="assessment_logs")
    op.drop_table("assessment_logs")
