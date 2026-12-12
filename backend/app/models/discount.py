import enum
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class DiscountStatus(str, enum.Enum):
    PENDING = "pending"    # در صف بررسی
    ACTIVE = "active"
    EXPIRED = "expired"
    REJECTED = "rejected"


class VerificationStatus(str, enum.Enum):
    VERIFIED = "verified"      # تأییدشده (اعتبارسنجی شده)
    UNVERIFIED = "unverified"  # تأییدنشده / خوانا نیست


class Discount(Base, TimestampMixin):
    """تخفیف اعلام‌شده توسط فروشگاه (distinct از مقایسه قیمت بازار)."""

    __tablename__ = "discounts"
    __table_args__ = (
        UniqueConstraint(
            "product_id", "store_id", "branch_id", "source_id", "start_date", "name",
            name="uq_discount_dedup",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(256), nullable=False)  # عنوان تخفیف/محصول اعلام‌شده
    product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id", ondelete="SET NULL"), index=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id", ondelete="CASCADE"), index=True, nullable=False)
    branch_id: Mapped[int | None] = mapped_column(
        ForeignKey("branches.id", ondelete="CASCADE"), index=True
    )  # خالی = تخفیف سراسری فروشگاه

    old_price: Mapped[float | None] = mapped_column(Float)
    new_price: Mapped[float | None] = mapped_column(Float)
    discount_percent: Mapped[float | None] = mapped_column(Float)  # درصد اعلام‌شده توسط فروشگاه
    currency: Mapped[str] = mapped_column(String(16), default="IRR", nullable=False)

    start_date: Mapped[date | None] = mapped_column(Date, index=True)
    end_date: Mapped[date | None] = mapped_column(Date, index=True)

    status: Mapped[DiscountStatus] = mapped_column(
        Enum(DiscountStatus), default=DiscountStatus.PENDING, index=True, nullable=False
    )
    verification: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus), default=VerificationStatus.UNVERIFIED, nullable=False
    )
    conditions: Mapped[str | None] = mapped_column(Text)  # شرایط خرید
    purchase_limit: Mapped[str | None] = mapped_column(String(128))  # تعداد مجاز خرید

    source_id: Mapped[int | None] = mapped_column(
        ForeignKey("discount_sources.id", ondelete="SET NULL"), index=True
    )
    source_url: Mapped[str | None] = mapped_column(String(1024))
    raw_data: Mapped[str | None] = mapped_column(Text)  # JSON خام منبع
    collected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    product: Mapped["Product | None"] = relationship(lazy="selectin")  # noqa: F821
    store: Mapped["Store"] = relationship(lazy="selectin")  # noqa: F821
    branch: Mapped["Branch | None"] = relationship(lazy="selectin")  # noqa: F821


class PriceRecord(Base, TimestampMixin):
    """تاریخچه قیمت: قیمت مشاهده‌شده یک محصول در یک فروشگاه/شعبه."""

    __tablename__ = "price_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id", ondelete="CASCADE"), index=True)
    branch_id: Mapped[int | None] = mapped_column(ForeignKey("branches.id", ondelete="CASCADE"), index=True)

    price: Mapped[float] = mapped_column(Float, nullable=False)
    previous_price: Mapped[float | None] = mapped_column(Float)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    source: Mapped[str | None] = mapped_column(String(256))
    verification: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus), default=VerificationStatus.UNVERIFIED, nullable=False
    )

    product: Mapped["Product"] = relationship(lazy="selectin")  # noqa: F821
    store: Mapped["Store"] = relationship(lazy="selectin")  # noqa: F821
