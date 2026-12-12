import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class SourceType(str, enum.Enum):
    WEBSITE = "website"
    ONLINE_SHOP = "online_shop"
    API = "api"
    TELEGRAM = "telegram"
    SOCIAL = "social"
    CATALOG = "catalog"
    IMAGE = "image"
    MANUAL = "manual"


class SourceStatus(str, enum.Enum):
    UNKNOWN = "unknown"
    OK = "ok"
    ERROR = "error"
    DISABLED = "disabled"


class DiscountSource(Base, TimestampMixin):
    __tablename__ = "discount_sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id", ondelete="CASCADE"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    source_type: Mapped[SourceType] = mapped_column(Enum(SourceType), nullable=False)
    url: Mapped[str | None] = mapped_column(String(1024))
    connector_key: Mapped[str | None] = mapped_column(String(64))  # کلید ماژول Connector
    # پیکربندی JSON اختصاصی Connector (نگاشت فیلدها، selectorها و...) — رشته JSON
    config: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    interval_minutes: Mapped[int] = mapped_column(Integer, default=360, nullable=False)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_status: Mapped[SourceStatus] = mapped_column(
        Enum(SourceStatus), default=SourceStatus.UNKNOWN, nullable=False
    )
    last_error: Mapped[str | None] = mapped_column(Text)

    store: Mapped["Store"] = relationship(back_populates="sources")  # noqa: F821
    runs: Mapped[list["CollectorRun"]] = relationship(  # noqa: F821
        back_populates="source", cascade="all, delete-orphan"
    )


class CollectorRunStatus(str, enum.Enum):
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"


class CollectorRun(Base, TimestampMixin):
    __tablename__ = "collector_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(
        ForeignKey("discount_sources.id", ondelete="CASCADE"), index=True, nullable=False
    )
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[CollectorRunStatus] = mapped_column(
        Enum(CollectorRunStatus), default=CollectorRunStatus.SUCCESS, nullable=False
    )
    found_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    new_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error: Mapped[str | None] = mapped_column(Text)

    source: Mapped[DiscountSource] = relationship(back_populates="runs")
