from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, utcnow

if TYPE_CHECKING:
    from app.models.url import ShortURL


class ClickEvent(Base):
    __tablename__ = "click_analytics"
    __table_args__ = (
        # Composite index for fast time-series aggregations per URL
        Index("ix_click_analytics_url_clicked", "url_id", "clicked_at"),
        Index("ix_click_analytics_url_visitor", "url_id", "visitor_identifier"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    url_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("urls.id", ondelete="CASCADE"), nullable=False, index=True
    )
    clicked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False, index=True
    )
    referrer: Mapped[str | None] = mapped_column(String(512), nullable=True)
    device_type: Mapped[str] = mapped_column(String(32), default="unknown", nullable=False)
    browser: Mapped[str] = mapped_column(String(64), default="unknown", nullable=False)
    country: Mapped[str | None] = mapped_column(String(64), nullable=True)
    visitor_identifier: Mapped[str | None] = mapped_column(String(64), nullable=True)

    url: Mapped["ShortURL"] = relationship("ShortURL", back_populates="clicks")
