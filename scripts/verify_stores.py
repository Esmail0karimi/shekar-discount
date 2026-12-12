"""راستی‌آزمایی دسترسی‌پذیری وب‌سایت‌های کاندید فروشگاه‌ها + seed در دیتابیس.

اجرا (از پوشه backend با venv فعال یا با مسیر python):

    python ../scripts/verify_stores.py                # فقط گزارش
    python ../scripts/verify_stores.py --seed          # گزارش + درج/به‌روزرسانی در دیتابیس

خروجی:
    docs/store-verification.md  — جدول وضعیت هر دامنه

نکته: این اسکریپت فقط «آیا دامنه پاسخ می‌دهد» را بررسی می‌کند؛ وجود فروشگاه،
آدرس و شعبه‌ها باید جداگانه (میدانی/منابع رسمی) تأیید شود.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
STORES_FILE = Path(__file__).resolve().parent / "stores_initial.json"
REPORT_FILE = ROOT / "docs" / "store-verification.md"
UA = (
    "ShekarDiscountBot/0.1 (+https://github.com/Esmail0karimi/shekar-discount; "
    "store-website-availability-check)"
)


def check_site(url: str) -> tuple[str, str]:
    """(status, detail) — status: reachable | unreachable | no-website"""
    if not url:
        return "no-website", "دامنه‌ای ثبت نشده"
    try:
        with httpx.Client(timeout=10, follow_redirects=True, headers={"User-Agent": UA}) as client:
            resp = client.get(url)
        if resp.status_code < 400:
            return "reachable", f"HTTP {resp.status_code}"
        return "unreachable", f"HTTP {resp.status_code}"
    except httpx.HTTPError as exc:
        return "unreachable", type(exc).__name__


def write_report(results: list[dict]) -> None:
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    lines = [
        "# گزارش راستی‌آزمایی دامنه‌های فروشگاه‌ها",
        "",
        f"- زمان اجرا: `{now}`",
        "- روش: درخواست HTTP به `website` ثبت‌شده در `scripts/stores_initial.json`",
        "- **محدودیت مهم:** `reachable` فقط یعنی دامنه پاسخ می‌دهد؛ وجود فروشگاه در ساری،",
        "  آدرس و شعبه‌ها باید به‌صورت میدانی یا از منابع رسمی تأیید شود.",
        "",
        "| فروشگاه | دامنه | وضعیت | جزئیات |",
        "|---|---|---|---|",
    ]
    for r in results:
        site = r["website"] or "—"
        lines.append(f"| {r['name']} | {site} | {r['status']} | {r['detail']} |")

    reachable = sum(1 for r in results if r["status"] == "reachable")
    lines += [
        "",
        f"خلاصه: {reachable} دامنه در دسترس، "
        f"{sum(1 for r in results if r['status'] == 'unreachable')} ناموفق، "
        f"{sum(1 for r in results if r['status'] == 'no-website')} بدون دامنه.",
        "",
    ]
    REPORT_FILE.write_text("\n".join(lines), encoding="utf-8")
    print(f"report written: {REPORT_FILE}")


def seed_db(results: list[dict]) -> None:
    sys.path.insert(0, str(ROOT / "backend"))
    from app.core.database import SessionLocal
    from app.models import Store

    db = SessionLocal()
    try:
        created = updated = 0
        for r in results:
            store = db.query(Store).filter(Store.slug == r["slug"]).first()
            if store is None:
                store = Store(slug=r["slug"], name=r["name"])
                db.add(store)
                created += 1
            store.name = r["name"]
            store.website = r["website"]
            store.last_checked_at = datetime.now(timezone.utc)
            note = f"[راستی‌آزمایی خودکار: {r['status']}] {r.get('notes') or ''}".strip()
            store.description = (store.description + "\n" if store.description else "") + note
            updated += 1
        db.commit()
        print(f"db seed: {created} created, {updated} updated")
    finally:
        db.close()


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", action="store_true", help="درج/به‌روزرسانی در دیتابیس")
    args = parser.parse_args()

    data = json.loads(STORES_FILE.read_text(encoding="utf-8"))
    results = []
    for item in data["stores"]:
        status, detail = check_site(item.get("website"))
        results.append({**item, "status": status, "detail": detail})
        print(f"{item['name']}: {status} ({detail})")

    write_report(results)
    if args.seed:
        seed_db(results)


if __name__ == "__main__":
    main()
