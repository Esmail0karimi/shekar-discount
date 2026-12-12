"""تولید فایل داده دمو برای نسخه استاتیک GitHub Pages.

از دیتابیس توسعه محلی، خروجی JSON برچسب‌دار می‌سازد:
    frontend/public/demo/data.json

اجرا: python scripts/generate_demo_data.py   (از ریشه پروژه یا هرجا با venv)
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

OUTPUT = ROOT / "frontend" / "public" / "demo" / "data.json"
NOTE = (
    "داده آزمایشی و برچسب‌دار — صرفاً برای نمایش عمومی رابط کاربری در GitHub Pages. "
    "این اطلاعات واقعی فروشگاه‌ها نیست."
)


def main() -> None:
    from app.core.database import SessionLocal
    from app.models import (
        Branch,
        Category,
        Discount,
        DiscountStatus,
        PriceRecord,
        Product,
        Store,
    )
    from app.services.insights import compute_insights

    db = SessionLocal()
    try:
        stores = db.query(Store).filter(Store.is_active.is_(True)).all()
        categories = db.query(Category).filter(Category.is_active.is_(True)).all()
        products = (
            db.query(Product)
            .filter(Product.is_active.is_(True), Product.merged_into_id.is_(None))
            .all()
        )
        discounts = (
            db.query(Discount).filter(Discount.status == DiscountStatus.ACTIVE).limit(100).all()
        )
        history_rows = db.query(PriceRecord).order_by(PriceRecord.recorded_at.asc()).all()

        stores_out = []
        for s in stores:
            stores_out.append(
                {
                    "id": s.id,
                    "name": s.name,
                    "slug": s.slug,
                    "description": s.description,
                    "address": s.address,
                    "phone": s.phone,
                    "website": s.website,
                    "telegram_channel": s.telegram_channel,
                    "lat": s.lat,
                    "lng": s.lng,
                    "is_active": s.is_active,
                    "branch_count": sum(1 for b in s.branches if b.is_active),
                    "last_checked_at": s.last_checked_at.isoformat() if s.last_checked_at else None,
                    "branches": [
                        {
                            "id": b.id,
                            "store_id": s.id,
                            "name": b.name,
                            "address": b.address,
                            "phone": b.phone,
                            "working_hours": b.working_hours,
                            "lat": b.lat,
                            "lng": b.lng,
                            "is_active": b.is_active,
                        }
                        for b in s.branches
                    ],
                }
            )

        products_out = [
            {
                "id": p.id,
                "name": p.name,
                "brand": p.brand,
                "category_id": p.category_id,
                "barcode": p.barcode,
                "weight": p.weight,
                "volume": p.volume,
                "unit": p.unit,
                "description": p.description,
                "image_url": p.image_url,
                "is_active": p.is_active,
            }
            for p in products
        ]

        discounts_out = []
        for d in discounts:
            discounts_out.append(
                {
                    "id": d.id,
                    "name": d.name,
                    "product_id": d.product_id,
                    "store_id": d.store_id,
                    "branch_id": d.branch_id,
                    "old_price": d.old_price,
                    "new_price": d.new_price,
                    "discount_percent": d.discount_percent,
                    "currency": d.currency,
                    "start_date": d.start_date.isoformat() if d.start_date else None,
                    "end_date": d.end_date.isoformat() if d.end_date else None,
                    "status": d.status.value,
                    "verification": d.verification.value,
                    "conditions": d.conditions,
                    "created_at": d.created_at.isoformat(),
                    "store_name": d.store.name if d.store else None,
                    "branch_name": d.branch.name if d.branch else None,
                    "product_name": d.product.name if d.product else d.name,
                    "product_brand": d.product.brand if d.product else None,
                    "computed_percent": _computed(d),
                }
            )

        history: dict[str, list] = {}
        for r in history_rows:
            history.setdefault(str(r.product_id), []).append(
                {
                    "recorded_at": r.recorded_at.isoformat(),
                    "price": r.price,
                    "store_id": r.store_id,
                    "store_name": _store_name(stores, r.store_id),
                    "verification": r.verification.value,
                }
            )

        insights: dict[str, dict] = {}
        for p in products:
            data = compute_insights(db, p.id)
            if data:
                # حذف فیلدهای datetime خام (غیر JSON)
                data.pop("generated_at", None)
                insights[str(p.id)] = data

        payload = {
            "_note": NOTE,
            "_generated_at": datetime.now(timezone.utc).isoformat(),
            "stores": stores_out,
            "categories": [
                {"id": c.id, "name": c.name, "slug": c.slug, "icon": c.icon} for c in categories
            ],
            "products": products_out,
            "discounts": discounts_out,
            "price_history": history,
            "insights": insights,
        }

        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
        print(
            f"wrote {OUTPUT} — stores={len(stores_out)} products={len(products_out)} "
            f"discounts={len(discounts_out)} history={sum(len(v) for v in history.values())}"
        )
    finally:
        db.close()


def _store_name(stores, store_id: int) -> str:
    for s in stores:
        if s.id == store_id:
            return s.name
    return f"#{store_id}"


def _computed(d) -> float | None:
    if d.old_price and d.new_price and d.new_price < d.old_price:
        return round((d.old_price - d.new_price) / d.old_price * 100, 2)
    return None


if __name__ == "__main__":
    main()
