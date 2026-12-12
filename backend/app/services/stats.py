from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.discount import Discount, DiscountStatus
from app.models.product import Product
from app.models.review import ReviewItem, ReviewStatus
from app.models.source import CollectorRun, DiscountSource, SourceStatus
from app.models.store import Branch, Store
from app.schemas.discount import DashboardStats


def get_dashboard_stats(db: Session) -> DashboardStats:
    day_ago = datetime.now(timezone.utc) - timedelta(hours=24)

    def count(model, *where) -> int:
        stmt = select(func.count()).select_from(model)
        for condition in where:
            stmt = stmt.where(condition)
        return db.execute(stmt).scalar_one()

    last_run = db.execute(
        select(CollectorRun.started_at).order_by(CollectorRun.started_at.desc()).limit(1)
    ).scalar_one_or_none()

    return DashboardStats(
        stores=count(Store, Store.is_active.is_(True)),
        branches=count(Branch, Branch.is_active.is_(True)),
        products=count(Product, Product.is_active.is_(True), Product.merged_into_id.is_(None)),
        active_discounts=count(Discount, Discount.status == DiscountStatus.ACTIVE),
        expired_discounts=count(Discount, Discount.status == DiscountStatus.EXPIRED),
        new_discounts_24h=count(Discount, Discount.created_at >= day_ago),
        pending_review=count(ReviewItem, ReviewItem.status == ReviewStatus.PENDING),
        sources_total=count(DiscountSource),
        sources_error=count(DiscountSource, DiscountSource.last_status == SourceStatus.ERROR),
        last_collector_run=last_run,
    )
