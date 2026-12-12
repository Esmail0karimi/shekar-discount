"""Connector نمونه برای آزمایش سامانه.

⚠️ داده‌های این Connector کاملاً آزمایشی و برچسب‌دار هستند و به‌عنوان
اطلاعات واقعی ارائه نمی‌شوند. برای فروشگاه‌های واقعی، Connector اختصاصی
همان فروشگاه (با رعایت شرایط استفاده منبع) پیاده‌سازی می‌شود.
"""

from app.collectors.base import BaseConnector, CollectedDiscount


class DemoConnector(BaseConnector):
    key = "demo"
    display_name = "داده آزمایشی (Demo)"

    def fetch(self, source_url: str | None, config: dict | None = None) -> list[CollectedDiscount]:
        return [
            CollectedDiscount(
                name="[آزمایشی] برنج طارم — تخفیف نمونه",
                store_slug="demo",
                old_price=1_200_000,
                new_price=960_000,
                discount_percent=20,
                product_name="برنج طارم",
                brand="نمونه",
                end_date=None,
                source_url=source_url,
                raw={"test_data": True},
            ),
            CollectedDiscount(
                name="[آزمایشی] روغن آفتابگردان — تخفیف نمونه",
                store_slug="demo",
                old_price=800_000,
                new_price=680_000,
                discount_percent=15,
                product_name="روغن آفتابگردان 1.5 لیتری",
                brand="نمونه",
                source_url=source_url,
                raw={"test_data": True},
            ),
        ]
