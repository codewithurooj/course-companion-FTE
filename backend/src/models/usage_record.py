"""
UsageRecord model — logs every AI/LLM invocation for cost tracking and auditing (FR-009).
"""
from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from sqlalchemy import String, Integer, Numeric, Index, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base


class UsageRecord(Base):
    __tablename__ = "usage_records"

    user_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    feature: Mapped[str] = mapped_column(
        String(50), nullable=False,
    )
    input_tokens: Mapped[int] = mapped_column(
        Integer, nullable=False,
    )
    output_tokens: Mapped[int] = mapped_column(
        Integer, nullable=False,
    )
    cost_usd: Mapped[Decimal] = mapped_column(
        Numeric(10, 6), nullable=False,
    )
    model_id: Mapped[str] = mapped_column(
        String(100), nullable=False,
    )
    request_metadata: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True,
    )

    # Relationships
    user: Mapped["User"] = relationship()

    __table_args__ = (
        Index("ix_usage_records_user_created", "user_id", "created_at"),
    )
