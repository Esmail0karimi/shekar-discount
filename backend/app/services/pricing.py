"""منطق اعتبارسنجی قیمت و محاسبه درصد تخفیف.

دو مفهوم جدا نگه داشته می‌شوند:
- discount_percent: درصد اعلام‌شده توسط فروشگاه
- computed_percent: درصد محاسبه‌شده از قیمت قبلی و جدید
"""

from app.models.discount import VerificationStatus


def compute_discount_percent(old_price: float | None, new_price: float | None) -> float | None:
    if not old_price or not new_price or old_price <= 0 or new_price <= 0:
        return None
    if new_price >= old_price:
        return 0.0
    return round((old_price - new_price) / old_price * 100, 2)


def validate_price_pair(
    old_price: float | None, new_price: float | None, declared_percent: float | None
) -> tuple[VerificationStatus, str | None]:
    """اعتبارسنجی قیمت‌ها. خروجی: (وضعیت اعتبارسنجی، پیام خطا)."""
    if old_price is None and new_price is None:
        if declared_percent is None:
            return VerificationStatus.UNVERIFIED, "قیمتی ثبت نشده است"
        return VerificationStatus.UNVERIFIED, "درصد اعلام‌شده بدون قیمت قابل اعتبارسنجی نیست"

    if old_price is not None and new_price is not None:
        if new_price > old_price:
            return VerificationStatus.UNVERIFIED, "قیمت جدید بزرگ‌تر از قیمت قبلی است"
        computed = compute_discount_percent(old_price, new_price)
        if (
            declared_percent is not None
            and computed is not None
            and abs(computed - declared_percent) > 5
        ):
            return VerificationStatus.UNVERIFIED, (
                f"درصد اعلام‌شده ({declared_percent}%) با درصد محاسبه‌شده ({computed}%) اختلاف دارد"
            )
        return VerificationStatus.VERIFIED, None

    return VerificationStatus.UNVERIFIED, "فقط یکی از دو قیمت ثبت شده است"


def discount_is_expired(end_date, today) -> bool:
    return end_date is not None and end_date < today
