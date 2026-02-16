"""
Chapter model — represents a single unit of learning content.
"""
from __future__ import annotations

from uuid import UUID

from sqlalchemy import String, Integer, Boolean, Text, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID, TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base


class Chapter(Base):
    __tablename__ = "chapters"

    course_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("courses.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    order: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(
        Integer, default=15, nullable=False
    )
    is_premium: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    current_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    searchable_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    search_vector = mapped_column(TSVECTOR, nullable=True)
    content_type: Mapped[str | None] = mapped_column(
        String(50), nullable=True, server_default="text"
    )

    course: Mapped["Course"] = relationship(back_populates="chapters")
    quiz: Mapped["Quiz | None"] = relationship(
        back_populates="chapter", uselist=False
    )
    content_versions: Mapped[list["ContentVersion"]] = relationship(
        back_populates="chapter", order_by="ContentVersion.version_number"
    )

    __table_args__ = (
        UniqueConstraint("course_id", "order", name="uq_chapter_order"),
    )
