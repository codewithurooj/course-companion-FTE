"""
CostCeiling model — configurable monthly spending limit per subscription tier (FR-011).
"""
from decimal import Decimal

from sqlalchemy import Integer, Numeric, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base
from src.models.user import SubscriptionTier


class CostCeiling(Base):
    __tablename__ = "cost_ceilings"

    tier: Mapped[SubscriptionTier] = mapped_column(
        SQLEnum(SubscriptionTier), nullable=False, unique=True,
    )
    monthly_limit_usd: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False,
    )
    warning_threshold_pct: Mapped[int] = mapped_column(
        Integer, nullable=False, default=80,
    )
