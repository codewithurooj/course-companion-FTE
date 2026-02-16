"""
ContentVersion model — tracks historical versions of chapter content.
"""
from __future__ import annotations

from uuid import UUID

from sqlalchemy import String, Integer, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base


class ContentVersion(Base):
    __tablename__ = "content_versions"

    chapter_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("chapters.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    content_path: Mapped[str] = mapped_column(String(500), nullable=False)
    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_by: Mapped[str | None] = mapped_column(String(255), nullable=True)

    chapter: Mapped["Chapter"] = relationship(back_populates="content_versions")

    __table_args__ = (
        UniqueConstraint(
            "chapter_id", "version_number", name="uq_chapter_version"
        ),
    )
