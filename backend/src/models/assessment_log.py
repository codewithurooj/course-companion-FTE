"""
AssessmentLog model — tracks every LLM assessment attempt for cost tracking, rate limiting, and audit.
"""
from decimal import Decimal
from uuid import UUID

from sqlalchemy import String, Integer, Numeric, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base


class AssessmentLog(Base):
    __tablename__ = "assessment_logs"

    user_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )
    input_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    output_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    total_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    estimated_cost: Mapped[Decimal] = mapped_column(
        Numeric(10, 6),
        nullable=False,
        default=0,
    )
    model_used: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="claude-sonnet",
    )
    evaluation_method: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )
    score: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )
    max_points: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    # Relationships
    user: Mapped["User"] = relationship()  # noqa: F821

    # Composite index for rate limiting queries
    __table_args__ = (
        Index(
            "ix_assessment_logs_user_date",
            "user_id",
            "created_at",
            postgresql_using="btree",
        ),
    )
