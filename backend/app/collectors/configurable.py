"""اتصال‌های قابل‌پیکربندی برای منابع واقعی (بدون نوشتن کد برای هر فروشگاه).

هر دو Connector از `DiscountSource.config` (JSON) برای نگاشت داده استفاده می‌کنند:

نمونه config برای GenericJsonConnector:
{
  "items_path": "data.products",
  "fields": {
    "name": "title",
    "old_price": "oldPrice",
    "new_price": "price",
    "discount_percent": "discount",
    "product_name": "name",
    "brand": "brand",
    "barcode": "barcode",
    "end_date": "endDate"
  }
}

نمونه config برای HtmlListConnector:
{
  "item_selector": ".product-card",
  "fields": {
    "name": "h3",
    "new_price": ".price",
    "old_price": ".old-price"
  }
}
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime
from typing import Any

from app.collectors.base import BaseConnector, CollectedDiscount
from app.collectors.http_client import CollectorFetchError, HttpFetcher, shared_fetcher

_PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
_NUMBER_RE = re.compile(r"(\d+(?:[.,]\d+)?)")


def normalize_number(value: Any) -> float | None:
    """تبدیل مقادیر قیمت (با ارقام فارسی/عربی و جداکننده) به عدد."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).translate(_PERSIAN_DIGITS).translate(_ARABIC_DIGITS)
    match = _NUMBER_RE.search(text.replace(",", ""))
    if not match:
        return None
    try:
        return float(match.group(1).replace(",", ""))
    except ValueError:
        return None


def parse_date(value: Any) -> date | None:
    if value is None:
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(text[:19] if "T" in text else text, fmt).date()
        except ValueError:
            continue
    return None


def dig(data: Any, path: str | None) -> Any:
    """دسترسی به مقدار با مسیر نقطه‌چین مثل 'data.products'."""
    if not path:
        return data
    current = data
    for part in path.split("."):
        if isinstance(current, dict):
            current = current.get(part)
        elif isinstance(current, list):
            try:
                current = current[int(part)]
            except (ValueError, IndexError):
                return None
        else:
            return None
        if current is None:
            return None
    return current


def build_discount(
    raw_item: Any,
    field_map: dict[str, str],
    store_slug: str | None = None,
    source_url: str | None = None,
) -> CollectedDiscount | None:
    if not isinstance(raw_item, dict):
        return None

    def get(field: str) -> Any:
        path = field_map.get(field)
        if not path:
            return None
        return dig(raw_item, path)

    name = get("name")
    product_name = get("product_name")
    if not name and not product_name:
        return None
    label = str(name or product_name).strip()
    if not label:
        return None

    old_price = normalize_number(get("old_price"))
    new_price = normalize_number(get("new_price"))
    percent = normalize_number(get("discount_percent"))
    if percent is not None and percent > 100:
        percent = None

    return CollectedDiscount(
        name=label[:256],
        store_slug=store_slug or "",
        old_price=old_price,
        new_price=new_price,
        discount_percent=percent,
        product_name=str(product_name).strip() if product_name else None,
        brand=str(get("brand")).strip() if get("brand") else None,
        barcode=str(get("barcode")).strip() if get("barcode") else None,
        end_date=parse_date(get("end_date")),
        start_date=parse_date(get("start_date")),
        source_url=source_url,
        conditions=str(get("conditions")) if get("conditions") else None,
        raw={"test_data": False},
    )


class GenericJsonConnector(BaseConnector):
    """دریافت لیست تخفیف از هر URL با پاسخ JSON و نگاشت فیلدها."""

    key = "json"
    display_name = "JSON API (قابل‌پیکربندی)"

    def __init__(self, fetcher: HttpFetcher | None = None):
        self.fetcher = fetcher or shared_fetcher

    def fetch(self, source_url: str | None, config: dict | None = None) -> list[CollectedDiscount]:
        if not source_url:
            raise CollectorFetchError("آدرس منبع تنظیم نشده است")
        config = config or {}
        items_path = config.get("items_path")
        field_map: dict[str, str] = config.get("fields") or {}
        if not field_map.get("name") and not field_map.get("product_name"):
            raise CollectorFetchError("config.fields باید name یا product_name داشته باشد")

        result = self.fetcher.get(source_url)
        try:
            data = json.loads(result.text.lstrip("﻿"))  # تحمل BOM احتمالی
        except json.JSONDecodeError as exc:
            raise CollectorFetchError(f"پاسخ JSON نامعتبر است: {exc}") from exc

        items = dig(data, items_path) if items_path else data
        if not isinstance(items, list):
            raise CollectorFetchError("مسیر items به لیست اشاره نمی‌کند")

        store_slug = config.get("store_slug") or ""
        out: list[CollectedDiscount] = []
        for raw in items:
            discount = build_discount(raw, field_map, store_slug=store_slug, source_url=result.url)
            if discount:
                out.append(discount)
        return out


class HtmlListConnector(BaseConnector):
    """استخراج تخفیف از صفحات HTML با selectorهای CSS (کاتالوگ/لیست قیمت)."""

    key = "html_list"
    display_name = "HTML List (قابل‌پیکربندی)"

    def __init__(self, fetcher: HttpFetcher | None = None):
        self.fetcher = fetcher or shared_fetcher

    def fetch(self, source_url: str | None, config: dict | None = None) -> list[CollectedDiscount]:
        if not source_url:
            raise CollectorFetchError("آدرس منبع تنظیم نشده است")
        from bs4 import BeautifulSoup

        config = config or {}
        item_selector = config.get("item_selector")
        field_selectors: dict[str, str] = config.get("fields") or {}
        if not item_selector:
            raise CollectorFetchError("config.item_selector الزامی است")
        if not field_selectors.get("name") and not field_selectors.get("product_name"):
            raise CollectorFetchError("config.fields باید name یا product_name داشته باشد")

        result = self.fetcher.get(source_url)
        soup = BeautifulSoup(result.text, "html.parser")
        nodes = soup.select(item_selector)
        if not nodes:
            return []

        store_slug = config.get("store_slug") or ""
        out: list[CollectedDiscount] = []
        for node in nodes:
            raw: dict[str, str] = {}
            for field, selector in field_selectors.items():
                found = node.select_one(selector)
                if found:
                    raw[field] = found.get_text(" ", strip=True)
            # نگاشت selectorها به ساختار فیلدهای build_discount
            field_map = {field: field for field in raw}
            discount = build_discount(raw, field_map, store_slug=store_slug, source_url=result.url)
            if discount:
                out.append(discount)
        return out
