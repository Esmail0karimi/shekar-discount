"""ارسال اعلان Web Push — فقط برای کاربرانی که مجوز مرورگر داده‌اند.

کلیدهای VAPID یک‌بار تولید و در پوشه داده (خارج از Git) ذخیره می‌شوند.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.engagement import PushSubscription

logger = logging.getLogger("shekar.push")

_vapid_private: Path | None = None
_public_key_cache: str | None = None


def _vapid_path() -> Path:
    data_dir = Path(settings.upload_dir).parent
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir / "vapid_private.pem"


def ensure_vapid_keys() -> tuple[Path, str]:
    """کلید خصوصی را در صورت نبود می‌سازد؛ کلید عمومی (base64url) را برمی‌گرداند."""
    global _vapid_private, _public_key_cache
    if _vapid_private and _public_key_cache:
        return _vapid_private, _public_key_cache

    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    from py_vapid import Vapid02
    from py_vapid.utils import b64urlencode

    path = _vapid_path()
    if path.exists():
        vapid = Vapid02.from_file(str(path))
    else:
        vapid = Vapid02()
        vapid.generate_keys()
        vapid.save_key(str(path))
        logger.info("VAPID keys generated at %s", path)

    raw = vapid.public_key.public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)
    public_b64 = b64urlencode(raw[1:] if raw[:1] == b"\x04" else raw)

    _vapid_private = path
    _public_key_cache = public_b64
    return path, public_b64


def get_public_key() -> str:
    return ensure_vapid_keys()[1]


def send_to_subscription(sub: PushSubscription, title: str, body: str, url: str = "/") -> bool:
    try:
        from pywebpush import WebPushException, webpush
    except ImportError:
        logger.warning("pywebpush not installed; push skipped")
        return False

    pem_path, _ = ensure_vapid_keys()
    try:
        webpush(
            subscription_info={
                "endpoint": sub.endpoint,
                "keys": {"p256dh": sub.p256dh, "auth": sub.auth},
            },
            data=json.dumps({"title": title, "body": body, "url": url}, ensure_ascii=False),
            vapid_claims={"sub": "mailto:admin@shekar-discount.local"},
            vapid_pem=str(pem_path),
        )
        return True
    except WebPushException as exc:
        status_code = getattr(getattr(exc, "response", None), "status_code", None)
        logger.warning("webpush failed (status=%s): %s", status_code, exc)
        if status_code in (404, 410):
            # اشتراک مرده — حذف برای جلوگیری از تلاش مجدد
            db = Session.object_session(sub)
            if db:
                db.delete(sub)
                db.commit()
        return False
    except Exception:  # noqa: BLE001
        logger.exception("unexpected push error")
        return False


def notify_subscribers(
    db: Session,
    title: str,
    body: str,
    url: str = "/",
    user_ids: list[int] | None = None,
) -> int:
    """ارسال به همه اشتراک‌ها (یا فقط کاربران مشخص). تعداد ارسال موفق را برمی‌گرداند."""
    stmt = select(PushSubscription)
    if user_ids is not None:
        if not user_ids:
            return 0
        stmt = stmt.where(PushSubscription.user_id.in_(user_ids))
    subs = db.execute(stmt).scalars().all()
    sent = 0
    for sub in subs:
        if send_to_subscription(sub, title, body, url):
            sent += 1
    return sent


def notify_users_for_discount(db: Session, discount) -> int:
    """اعلان کاربرانی که این محصول/فروشگاه را در علاقه‌مندی دارند."""
    from app.models.discount import DiscountStatus
    from app.models.engagement import Favorite

    if discount.status != DiscountStatus.ACTIVE:
        return 0

    target_pairs: list[tuple[str, int]] = []
    if discount.product_id:
        target_pairs.append(("product", discount.product_id))
    if discount.store_id:
        target_pairs.append(("store", discount.store_id))
    if not target_pairs:
        return 0

    user_ids: set[int] = set()
    for kind, target in target_pairs:
        rows = db.execute(
            select(Favorite.user_id).where(Favorite.kind == kind, Favorite.target_id == target)
        ).scalars()
        user_ids.update(rows)
    if not user_ids:
        return 0

    percent = f" ({int(discount.discount_percent)}٪)" if discount.discount_percent else ""
    return notify_subscribers(
        db,
        title=f"تخفیف جدید{percent}: {discount.name[:60]}",
        body=f"برای مشاهده جزئیات و قیمت فروشگاه‌ها روی اعلان بزنید",
        url=f"/products/{discount.product_id}" if discount.product_id else "/products",
        user_ids=list(user_ids),
    )


def notify_ending_soon(db: Session, hours: int = 24) -> int:
    """هشدار پایان تخفیف‌های نزدیک به مهلت — برای همه مشترکان اعلان."""
    from datetime import datetime, timedelta, timezone

    from app.models.discount import Discount, DiscountStatus

    now = datetime.now(timezone.utc)
    limit = (now + timedelta(hours=hours)).date()
    discounts = (
        db.execute(
            select(Discount).where(
                Discount.status == DiscountStatus.ACTIVE,
                Discount.end_date.is_not(None),
                Discount.end_date <= limit,
            )
        )
        .scalars()
        .all()
    )
    sent = 0
    for d in discounts:
        sent += notify_subscribers(
            db,
            title=f"پایان تخفیف: {d.name[:60]}",
            body=f"تخفیف تا {d.end_date.isoformat()} معتبر است — فرصت را از دست ندهید",
            url=f"/products/{d.product_id}" if d.product_id else "/products",
        )
    return sent
