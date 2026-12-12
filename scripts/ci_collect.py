"""جمع‌آوری دوره‌ای داده در GitHub Actions (یا هر محیط دیگر).

کارها:
1. ساخت دیتابیس موقت CI و seed فروشگاه‌های فهرست اولیه
2. راستی‌آزمایی زنده دامنه‌ها + بررسی اینکه آیا محتوای قیمت دارند
3. اجرای Connectorهای پیکربندی‌شده (scripts/sources_ci.json — در صورت وجود)
4. به‌روزرسانی frontend/public/demo/data.json (داده سایت زنده)
5. نوشتن docs/ci-collection-report.md

خروجی‌ها توسط Workflow گیت‌هاب Commit می‌شوند تا Pages خودکار به‌روز شود.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# محیط CI: دیتابیس موقت — باید قبل از هر import از app تنظیم شود
os.environ.setdefault("DATABASE_URL", f"sqlite:///{ROOT / 'backend' / 'data' / 'ci.db'}")
os.environ.setdefault("COLLECTOR_ENABLED", "false")
sys.path.insert(0, str(ROOT / "backend"))

STORES_FILE = ROOT / "scripts" / "stores_initial.json"
SOURCES_FILE = ROOT / "scripts" / "sources_ci.json"
REPORT_FILE = ROOT / "docs" / "ci-collection-report.md"
UA = (
    "ShekarDiscountBot/0.1 (+https://github.com/Esmail0karimi/shekar-discount; "
    "scheduled-collection)"
)

PRICE_HINTS = ("تومان", "قیمت", "تخفیف", "ریال")


def probe_site(url: str) -> tuple[str, str, bool]:
    """(status, detail, has_price_content)"""
    if not url:
        return "no-website", "دامنه‌ای ثبت نشده", False
    try:
        import httpx

        with httpx.Client(
            timeout=12, follow_redirects=True, headers={"User-Agent": UA}
        ) as client:
            resp = client.get(url)
        if resp.status_code >= 400:
            return "unreachable", f"HTTP {resp.status_code}", False
        body = resp.text[:300_000].lower()
        has_price = any(h in body for h in PRICE_HINTS)
        return "reachable", f"HTTP {resp.status_code}", has_price
    except Exception as exc:  # noqa: BLE001
        return "unreachable", type(exc).__name__, False


def seed_stores(db) -> list[dict]:
    from app.models import Store

    data = json.loads(STORES_FILE.read_text(encoding="utf-8"))
    results = []
    for item in data["stores"]:
        store = db.query(Store).filter(Store.slug == item["slug"]).first()
        if store is None:
            store = Store(slug=item["slug"], name=item["name"])
            db.add(store)
        store.name = item["name"]
        store.website = item.get("website")
        store.last_checked_at = datetime.now(timezone.utc)
        results.append(item)
    db.commit()
    return results


def seed_sources(db) -> int:
    """منابع CI (فایل نسخه‌دار) — برای Connectorهای واقعی تأییدشده."""
    from app.models import DiscountSource, SourceType, Store

    if not SOURCES_FILE.exists():
        return 0
    payload = json.loads(SOURCES_FILE.read_text(encoding="utf-8"))
    count = 0
    for item in payload.get("sources", []):
        store = db.query(Store).filter(Store.slug == item["store_slug"]).first()
        if store is None:
            continue
        existing = (
            db.query(DiscountSource).filter(DiscountSource.name == item["name"]).first()
        )
        if existing is None:
            db.add(
                DiscountSource(
                    store_id=store.id,
                    name=item["name"],
                    source_type=SourceType(item.get("source_type", "website")),
                    url=item.get("url"),
                    connector_key=item.get("connector_key"),
                    config=json.dumps(item.get("config"), ensure_ascii=False)
                    if item.get("config")
                    else None,
                    interval_minutes=int(item.get("interval_minutes", 360)),
                    is_active=bool(item.get("is_active", True)),
                )
            )
            count += 1
    db.commit()
    return count


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    now = datetime.now(timezone.utc)

    from app.collectors.registry import run_due_sources
    from app.core.database import SessionLocal
    from app.cli import init_db, seed_demo, seed_price_history

    init_db()
    # مبنا: داده آزمایشی برچسب‌دار (تا سایت خالی نماند)
    try:
        seed_demo()
    except Exception as exc:  # noqa: BLE001
        print(f"demo seed failed: {exc}")

    db = SessionLocal()
    try:
        stores = seed_stores(db)
        new_sources = seed_sources(db)
        # تاریخچه قیمت نمونه بعد از ثبت فروشگاه‌ها (نمودار غنی‌تر)
        try:
            from app.cli import seed_price_history

            seed_price_history()
        except Exception as exc:  # noqa: BLE001
            print(f"price history seed failed: {exc}")

        # راستی‌آزمایی زنده
        probes = []
        for item in stores:
            status, detail, has_price = probe_site(item.get("website"))
            probes.append(
                {**item, "status": status, "detail": detail, "has_price": has_price}
            )
            print(f"probe {item['slug']}: {status} ({detail}) price={has_price}")

        # اجرای Connectorهای سررسیدشده
        try:
            runs = run_due_sources(db)
        except Exception as exc:  # noqa: BLE001
            runs = 0
            print(f"collectors failed: {exc}")

        from app.models import Discount

        real_discounts = (
            db.query(Discount)
            .filter(Discount.raw_data.isnot(None), ~Discount.raw_data.contains("test_data"))
            .count()
        )
        reachable = [p for p in probes if p["status"] == "reachable"]
        with_price = [p for p in reachable if p["has_price"]]

        # به‌روزرسانی داده سایت زنده
        import generate_demo_data

        generate_demo_data.main()
        data_path = ROOT / "frontend" / "public" / "demo" / "data.json"
        payload = json.loads(data_path.read_text(encoding="utf-8"))
        payload["_auto_updated_at"] = now.isoformat()
        payload["_collection"] = {
            "reachable_sites": len(reachable),
            "sites_with_price_content": len(with_price),
            "collector_runs": runs,
            "real_discounts_in_db": real_discounts,
            "sources_configured": new_sources,
        }
        data_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8"
        )

        # گزارش
        lines = [
            "# گزارش جمع‌آوری خودکار (GitHub Actions)",
            "",
            f"- زمان اجرا (UTC): `{now.isoformat()}`",
            f"- دامنه‌های در دسترس از سرور CI: **{len(reachable)} از {len(probes)}**",
            f"- اجرای Collector: {runs} · تخفیف‌های غیرآزمایشی ثبت‌شده: {real_discounts}",
            f"- منابع پیکربندی‌شده در این اجرا: {new_sources}",
            "",
            "| فروشگاه | دامنه | وضعیت | جزئیات | محتوای قیمت |",
            "|---|---|---|---|---|",
        ]
        for p in probes:
            price_mark = "✅" if p["has_price"] else "—"
            lines.append(
                f"| {p['name']} | {p.get('website') or '—'} | {p['status']} | {p['detail']} | {price_mark} |"
            )
        lines += [
            "",
            "این گزارش هر بار با اجرای Workflow جمع‌آوری به‌روز می‌شود.",
            "",
        ]
        REPORT_FILE.write_text("\n".join(lines), encoding="utf-8")
        print(f"report: {REPORT_FILE}")
        print(
            f"summary: reachable={len(reachable)}/{len(probes)} "
            f"with_price={len(with_price)} runs={runs} real={real_discounts}"
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()
