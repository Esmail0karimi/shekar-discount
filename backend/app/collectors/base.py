"""کلاس پایه Connectorها.

هر فروشگاه یک ماژول مستقل دارد. خروجی هر Connector باید لیستی از
`CollectedDiscount` باشد؛ خطای یک منبع نباید سایر Connectorها را متوقف کند.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date


@dataclass
class CollectedDiscount:
    name: str
    store_slug: str
    old_price: float | None = None
    new_price: float | None = None
    discount_percent: float | None = None
    product_name: str | None = None
    brand: str | None = None
    barcode: str | None = None
    branch_name: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    source_url: str | None = None
    conditions: str | None = None
    purchase_limit: str | None = None
    raw: dict = field(default_factory=dict)


class BaseConnector(ABC):
    """اینترفیس مشترک همه Connectorها."""

    key: str = ""
    display_name: str = ""

    @abstractmethod
    def fetch(self, source_url: str | None, config: dict | None = None) -> list[CollectedDiscount]:
        """منبع را بررسی و لیست تخفیف‌های جدید را برگرداند.

        `config` پیکربندی JSON ثبت‌شده روی منبع است (اختیاری).
        """
        raise NotImplementedError
