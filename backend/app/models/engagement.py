from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class Favorite(Base, TimestampMixin):
    """علاقه‌مندی کاربر (همگام‌شده بین دستگاه‌ها)."""

    __tablename__ = "favorites"
    __table_args__ = (
        UniqueConstraint("user_id", "kind", "target_id", name="uq_favorite_user_kind_target"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    # product | discount | store
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    target_id: Mapped[int] = mapped_column(nullable=False)
    label: Mapped[str | None] = mapped_column(String(256))

    user: Mapped["User"] = relationship(lazy="selectin")  # noqa: F821


class PushSubscription(Base, TimestampMixin):
    """اشتراک Web Push مرورگر کاربر — اعلان فقط با مجوز صریح خود کاربر ارسال می‌شود."""

    __tablename__ = "push_subscriptions"

    id: Mapped[int] = mapped_column(primary_key=True)
    endpoint: Mapped[str] = mapped_column(String(1024), unique=True, index=True)
    p256dh: Mapped[str] = mapped_column(String(256), nullable=False)
    auth: Mapped[str] = mapped_column(String(256), nullable=False)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)

    user: Mapped["User | None"] = relationship(lazy="selectin")  # noqa: F821
