from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class Category(Base, TimestampMixin):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id", ondelete="SET NULL"), index=True)
    icon: Mapped[str | None] = mapped_column(String(64))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    parent: Mapped["Category | None"] = relationship(remote_side=[id], lazy="selectin")


class Product(Base, TimestampMixin):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(256), index=True, nullable=False)
    english_name: Mapped[str | None] = mapped_column(String(256))
    brand: Mapped[str | None] = mapped_column(String(128), index=True)
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id", ondelete="SET NULL"), index=True)
    image_url: Mapped[str | None] = mapped_column(String(512))
    barcode: Mapped[str | None] = mapped_column(String(64), index=True)
    weight: Mapped[float | None] = mapped_column()
    volume: Mapped[float | None] = mapped_column()
    unit: Mapped[str | None] = mapped_column(String(32))  # kg, g, l, ml, ...
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    # ادغام محصولات تکراری: اگر set شود، این محصول در لیست‌ها نادیده گرفته می‌شود
    merged_into_id: Mapped[int | None] = mapped_column(
        ForeignKey("products.id", ondelete="SET NULL"), index=True
    )

    category: Mapped[Category | None] = relationship(lazy="selectin")
    merged_into: Mapped["Product | None"] = relationship(remote_side=[id], lazy="selectin")
