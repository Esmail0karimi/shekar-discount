"""تحلیل قیمت: آمار مقایسه‌ای، روند و داوری «تخفیف واقعی در برابر تبلیغاتی».

قوانین داوری (شفاف و قابل بازبینی):
- با کمتر از ۳ رکورد تاریخچه → unknown (بدون قضاوت)
- new_price نزدیک/زیر کمترین قیمت تاریخی (≤ ۲٪ بالاتر) → real
- new_price بیش از ۱۵٪ زیر میانگین تاریخی → real
- new_price نزدیک میانگین تاریخی (≥ ۹۵٪ آن) → advertising
- در غیر این صورت → normal
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.discount import Discount, DiscountStatus, PriceRecord, VerificationStatus
from app.models.product import Product
from app.models.store import Store

VERDICT_LABELS = {
    "real": "تخفیف واقعی",
    "normal": "تخفیف معمولی",
    "advertising": "احتمال تخفیف تبلیغاتی",
    "unknown": "بدون تاریخچه کافی",
}


@dataclass
class PriceStats:
    min: float | None = None
    max: float | None = None
    avg: float | None = None
    count: int = 0
    spread_percent: float | None = None
    cheapest_store_id: int | None = None
    cheapest_store_name: str | None = None


def _daily_averages(records: list[PriceRecord]) -> list[tuple[str, float]]:
    buckets: dict[str, list[float]] = {}
    for r in records:
        day = r.recorded_at.date().isoformat()
        buckets.setdefault(day, []).append(r.price)
    return sorted((day, sum(vals) / len(vals)) for day, vals in buckets.items())


def compute_trend(records: list[PriceRecord]) -> dict:
    series = _daily_averages(records)
    if len(series) < 4:
        return {"direction": "unknown", "change_percent": None, "points": len(series)}
    half = len(series) // 2
    first = sum(v for _, v in series[:half]) / half
    second = sum(v for _, v in series[half:]) / (len(series) - half)
    if first <= 0:
        return {"direction": "unknown", "change_percent": None, "points": len(series)}
    change = round((second - first) / first * 100, 2)
    if change <= -3:
        direction = "down"
    elif change >= 3:
        direction = "up"
    else:
        direction = "flat"
    return {"direction": direction, "change_percent": change, "points": len(series)}


def latest_prices(records: list[PriceRecord]) -> list[PriceRecord]:
    """آخرین رکورد هر (فروشگاه، شعبه)."""
    seen: dict[tuple[int, int | None], PriceRecord] = {}
    for r in sorted(records, key=lambda x: x.recorded_at, reverse=True):
        key = (r.store_id, r.branch_id)
        if key not in seen:
            seen[key] = r
    return sorted(seen.values(), key=lambda x: x.price)


def compute_stats(current: list[PriceRecord], store_names: dict[int, str]) -> PriceStats:
    if not current:
        return PriceStats()
    prices = [r.price for r in current]
    cheapest = current[0]  # مرتب‌شده صعودی
    stats = PriceStats(
        min=min(prices),
        max=max(prices),
        avg=round(sum(prices) / len(prices), 2),
        count=len(prices),
        cheapest_store_id=cheapest.store_id,
        cheapest_store_name=store_names.get(cheapest.store_id),
    )
    if stats.min and stats.min > 0:
        stats.spread_percent = round((stats.max - stats.min) / stats.min * 100, 2)
    return stats


def judge_discount(
    discount: Discount,
    history: list[PriceRecord],
) -> dict:
    verdict = "unknown"
    reason = "تاریخچه قیمت کافی برای قضاوت وجود ندارد"
    vs_avg: float | None = None
    hist_min: float | None = None

    prices = [r.price for r in history]
    if len(prices) >= 3 and discount.new_price:
        hist_min = min(prices)
        hist_avg = sum(prices) / len(prices)
        if hist_avg > 0:
            vs_avg = round((discount.new_price - hist_avg) / hist_avg * 100, 2)
        # اولویت با «نزدیک میانگین» (تبلیغاتی) است؛ چون در تاریخچه ثابت،
        # قیمت نزدیک کف همان قیمت نزدیک میانگین است
        if hist_avg > 0 and discount.new_price >= hist_avg * 0.95:
            verdict = "advertising"
            reason = "قیمت نزدیک میانگین تاریخی است؛ احتمال تخفیف تبلیغاتی"
        elif discount.new_price <= hist_min * 1.02:
            verdict = "real"
            reason = "زیر یا نزدیک کمترین قیمت ثبت‌شده تاریخی است"
        elif hist_avg > 0 and discount.new_price <= hist_avg * 0.85:
            verdict = "real"
            reason = "بیش از ۱۵٪ کمتر از میانگین قیمت تاریخی است"
        else:
            verdict = "normal"
            reason = "کمتر از میانگین اما نه در محدوده کمترین قیمت تاریخی"

    return {
        "discount_id": discount.id,
        "store_id": discount.store_id,
        "old_price": discount.old_price,
        "new_price": discount.new_price,
        "discount_percent": discount.discount_percent,
        "verdict": verdict,
        "verdict_label": VERDICT_LABELS[verdict],
        "reason": reason,
        "vs_history_avg_percent": vs_avg,
        "history_min_price": hist_min,
        "verification": discount.verification.value if discount.verification else None,
        "end_date": discount.end_date.isoformat() if discount.end_date else None,
    }


def compute_insights(db: Session, product_id: int) -> dict | None:
    product = db.get(Product, product_id)
    if product is None:
        return None

    records = (
        db.execute(
            select(PriceRecord)
            .where(PriceRecord.product_id == product_id)
            .order_by(PriceRecord.recorded_at.asc())
        )
        .scalars()
        .all()
    )
    store_names = {s.id: s.name for s in db.execute(select(Store)).scalars()}

    current = latest_prices(list(records))
    stats = compute_stats(current, store_names)
    trend = compute_trend(list(records))

    current_prices = []
    for r in current:
        is_cheapest = stats.cheapest_store_id == r.store_id
        diff = None
        if stats.min and stats.min > 0 and r.price:
            diff = round((r.price - stats.min) / stats.min * 100, 2)
        current_prices.append(
            {
                "store_id": r.store_id,
                "store_name": store_names.get(r.store_id, f"#{r.store_id}"),
                "branch_id": r.branch_id,
                "price": r.price,
                "previous_price": r.previous_price,
                "recorded_at": r.recorded_at.isoformat(),
                "verification": r.verification.value,
                "is_cheapest": is_cheapest,
                "diff_from_cheapest_percent": diff,
            }
        )

    discounts = (
        db.execute(
            select(Discount).where(
                Discount.product_id == product_id,
                Discount.status == DiscountStatus.ACTIVE,
                Discount.new_price.is_not(None),
            )
        )
        .scalars()
        .all()
    )
    verdicts = []
    for d in discounts:
        # قیمتِ خودِ این تخفیف (که هنگام فعال‌سازی ثبت شده) از تاریخچه داوری حذف می‌شود
        # تا قیمت خودش به‌اشتباه «کف تاریخی» تلقی نشود
        own_source = f"discount:{d.id}"
        history_for_store = [
            r for r in records if r.store_id == d.store_id and r.source != own_source
        ] or [r for r in records if r.source != own_source]
        item = judge_discount(d, history_for_store)
        item["store_name"] = store_names.get(d.store_id, f"#{d.store_id}")
        verdicts.append(item)

    days = 0
    if records:
        days = (records[-1].recorded_at.date() - records[0].recorded_at.date()).days + 1

    return {
        "product_id": product_id,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "history_days": days,
        "history_points": len(records),
        "stats": stats.__dict__,
        "current_prices": current_prices,
        "trend": trend,
        "discounts": verdicts,
        "note": "داوری بر اساس تاریخچه قیمت همین محصول محاسبه می‌شود",
    }
