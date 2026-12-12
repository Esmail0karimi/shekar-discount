"""ثبت و اجرای Connectorها و ذخیره امن نتایج (با جلوگیری از تکرار)."""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.collectors.base import BaseConnector, CollectedDiscount
from app.collectors.configurable import GenericJsonConnector, HtmlListConnector
from app.collectors.demo import DemoConnector
from app.models.discount import Discount, DiscountStatus, VerificationStatus
from app.models.product import Product
from app.models.source import CollectorRun, CollectorRunStatus, DiscountSource, SourceStatus
from app.models.store import Store
from app.services.pricing import validate_price_pair

CONNECTORS: dict[str, type[BaseConnector]] = {
    DemoConnector.key: DemoConnector,
    GenericJsonConnector.key: GenericJsonConnector,
    HtmlListConnector.key: HtmlListConnector,
}


def get_connector(key: str) -> BaseConnector | None:
    cls = CONNECTORS.get(key)
    return cls() if cls else None


def _find_or_create_product(db: Session, item: CollectedDiscount) -> Product | None:
    if not item.product_name:
        return None
    stmt = select(Product).where(Product.is_active.is_(True), Product.merged_into_id.is_(None))
    if item.barcode:
        product = db.execute(stmt.where(Product.barcode == item.barcode)).scalars().first()
        if product:
            return product
    product = db.execute(
        stmt.where(Product.name == item.product_name, Product.brand == item.brand)
    ).scalars().first()
    if product:
        return product
    product = Product(name=item.product_name, brand=item.brand, barcode=item.barcode)
    db.add(product)
    db.flush()
    return product


def _find_store(db: Session, slug: str) -> Store | None:
    return db.execute(select(Store).where(Store.slug == slug)).scalars().first()


def _is_duplicate(db: Session, source_id: int, item: CollectedDiscount, store_id: int) -> bool:
    stmt = select(Discount).where(
        Discount.source_id == source_id,
        Discount.store_id == store_id,
        Discount.name == item.name,
    )
    if item.start_date:
        stmt = stmt.where(Discount.start_date == item.start_date)
    return db.execute(stmt).first() is not None


def _parse_config(raw: str | None) -> dict:
    if not raw:
        return {}
    import json

    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def run_source(db: Session, source: DiscountSource) -> CollectorRun:
    """یک بار بررسی منبع را اجرا کرده و نتایج جدید را ذخیره می‌کند."""
    started = datetime.now(timezone.utc)
    run = CollectorRun(source_id=source.id, started_at=started)
    found = 0
    new = 0
    try:
        connector = get_connector(source.connector_key or "")
        if connector is None:
            raise RuntimeError(f"Connector '{source.connector_key}' ثبت نشده است")
        config = _parse_config(source.config)
        items = connector.fetch(source.url, config)
        found = len(items)
        store = db.get(Store, source.store_id)
        for item in items:
            target_store = _find_store(db, item.store_slug) if item.store_slug else store
            if target_store is None:
                target_store = store
            if _is_duplicate(db, source.id, item, target_store.id):
                continue
            verification, _ = validate_price_pair(
                item.old_price, item.new_price, item.discount_percent
            )
            product = _find_or_create_product(db, item)
            db.add(
                Discount(
                    name=item.name,
                    product_id=product.id if product else None,
                    store_id=target_store.id,
                    old_price=item.old_price,
                    new_price=item.new_price,
                    discount_percent=item.discount_percent,
                    start_date=item.start_date,
                    end_date=item.end_date,
                    status=DiscountStatus.PENDING,
                    verification=verification,
                    conditions=item.conditions,
                    purchase_limit=item.purchase_limit,
                    source_id=source.id,
                    source_url=item.source_url,
                    raw_data=str(item.raw) if item.raw else None,
                    collected_at=started,
                )
            )
            new += 1
        run.status = CollectorRunStatus.SUCCESS
        source.last_status = SourceStatus.OK
        source.last_error = None
    except Exception as exc:
        run.status = CollectorRunStatus.FAILED
        run.error = str(exc)[:2000]
        source.last_status = SourceStatus.ERROR
        source.last_error = str(exc)[:2000]

    run.finished_at = datetime.now(timezone.utc)
    run.found_count = found
    run.new_count = new
    source.last_checked_at = run.finished_at
    db.add(run)
    db.commit()
    return run


def run_due_sources(db: Session) -> int:
    """همه منابع فعال که موعد بررسی‌شان رسیده را اجرا می‌کند. تعداد اجراها را برمی‌گرداند."""
    now = datetime.now(timezone.utc)
    sources = (
        db.execute(select(DiscountSource).where(DiscountSource.is_active.is_(True))).scalars().all()
    )
    count = 0
    for source in sources:
        due = source.last_checked_at is None
        if not due:
            last = source.last_checked_at
            if last.tzinfo is None:
                last = last.replace(tzinfo=timezone.utc)
            due = (now - last).total_seconds() >= source.interval_minutes * 60
        if due:
            run_source(db, source)
            count += 1
    return count
