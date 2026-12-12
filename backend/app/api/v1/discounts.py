from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_editor
from app.models.discount import Discount, DiscountStatus, PriceRecord, VerificationStatus
from app.models.product import Product
from app.models.store import Branch, Store
from app.models.user import User
from app.schemas.discount import (
    DiscountIn,
    DiscountOut,
    DiscountStatusIn,
    PriceHistoryPoint,
    PriceRecordIn,
    PriceRecordOut,
)
from app.services.pricing import compute_discount_percent, validate_price_pair

router = APIRouter()


def _to_out(d: Discount) -> DiscountOut:
    out = DiscountOut.model_validate(d)
    out.store_name = d.store.name if d.store else None
    out.branch_name = d.branch.name if d.branch else None
    out.product_name = d.product.name if d.product else d.name
    out.product_brand = d.product.brand if d.product else None
    out.computed_percent = compute_discount_percent(d.old_price, d.new_price)
    return out


@router.get("/discounts", response_model=list[DiscountOut])
def list_discounts(
    store_id: int | None = Query(None),
    branch_id: int | None = Query(None),
    product_id: int | None = Query(None),
    category_id: int | None = Query(None),
    status_filter: DiscountStatus | None = Query(None, alias="status"),
    min_percent: float | None = Query(None, ge=0, le=100),
    max_price: float | None = Query(None, gt=0),
    ending_within_days: int | None = Query(None, ge=0, le=365),
    q: str | None = Query(None, max_length=256),
    sort: str = Query("newest", pattern=r"^(newest|highest_percent|lowest_price|ending_soon)$"),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[DiscountOut]:
    stmt = select(Discount)
    if store_id:
        stmt = stmt.where(Discount.store_id == store_id)
    if branch_id:
        stmt = stmt.where(Discount.branch_id == branch_id)
    if product_id:
        stmt = stmt.where(Discount.product_id == product_id)
    if status_filter:
        stmt = stmt.where(Discount.status == status_filter)
    if category_id:
        stmt = stmt.join(Product, Discount.product_id == Product.id).where(
            Product.category_id == category_id
        )
    if min_percent is not None:
        # فیلتر روی مقدار بزرگ‌تر درصد (اعلام‌شده یا محاسبه‌شده)
        computed = (Discount.old_price - Discount.new_price) / Discount.old_price * 100
        stmt = stmt.where(
            (Discount.discount_percent >= min_percent) | (computed >= min_percent)
        )
    if max_price is not None:
        stmt = stmt.where(Discount.new_price <= max_price)
    if ending_within_days is not None:
        limit_date = date.today() + timedelta(days=ending_within_days)
        stmt = stmt.where(Discount.end_date.is_not(None), Discount.end_date <= limit_date)
    if q:
        stmt = stmt.where(Discount.name.contains(q))

    if sort == "newest":
        stmt = stmt.order_by(Discount.created_at.desc())
    elif sort == "highest_percent":
        stmt = stmt.order_by(Discount.discount_percent.desc().nullslast(), Discount.created_at.desc())
    elif sort == "lowest_price":
        stmt = stmt.order_by(Discount.new_price.asc().nullslast(), Discount.created_at.desc())
    elif sort == "ending_soon":
        stmt = stmt.order_by(Discount.end_date.asc().nullslast(), Discount.created_at.desc())

    discounts = db.execute(stmt.limit(limit)).scalars().all()
    return [_to_out(d) for d in discounts]


@router.get("/discounts/{discount_id}", response_model=DiscountOut)
def get_discount(discount_id: int, db: Session = Depends(get_db)) -> DiscountOut:
    d = db.get(Discount, discount_id)
    if d is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="تخفیف یافت نشد")
    return _to_out(d)


@router.post("/discounts", response_model=DiscountOut, status_code=status.HTTP_201_CREATED)
def create_discount(
    payload: DiscountIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_editor),
) -> DiscountOut:
    if db.get(Store, payload.store_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="فروشگاه یافت نشد")
    if payload.branch_id and db.get(Branch, payload.branch_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="شعبه یافت نشد")
    if payload.product_id and db.get(Product, payload.product_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="محصول یافت نشد")

    verification, _ = validate_price_pair(
        payload.old_price, payload.new_price, payload.discount_percent
    )
    data = payload.model_dump()
    data["verification"] = verification
    data["status"] = DiscountStatus.PENDING
    data["collected_at"] = datetime.now(timezone.utc)
    discount = Discount(**data)
    db.add(discount)
    db.commit()
    db.refresh(discount)
    return _to_out(discount)


@router.patch("/discounts/{discount_id}/status", response_model=DiscountOut)
def change_discount_status(
    discount_id: int,
    payload: DiscountStatusIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_editor),
) -> DiscountOut:
    d = db.get(Discount, discount_id)
    if d is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="تخفیف یافت نشد")
    previous_status = d.status
    d.status = payload.status

    # با فعال شدن تخفیف دارای محصول و قیمت، قیمت در تاریخچه ثبت می‌شود
    if (
        payload.status == DiscountStatus.ACTIVE
        and previous_status != DiscountStatus.ACTIVE
        and d.product_id
        and d.new_price
    ):
        from datetime import datetime, timedelta, timezone

        from app.models.discount import PriceRecord

        cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
        recent = (
            db.query(PriceRecord)
            .filter(
                PriceRecord.product_id == d.product_id,
                PriceRecord.store_id == d.store_id,
                PriceRecord.branch_id == d.branch_id,
                PriceRecord.recorded_at >= cutoff,
                PriceRecord.price == d.new_price,
            )
            .first()
        )
        if recent is None:
            db.add(
                PriceRecord(
                    product_id=d.product_id,
                    store_id=d.store_id,
                    branch_id=d.branch_id,
                    price=d.new_price,
                    previous_price=d.old_price,
                    source=f"discount:{d.id}",
                    verification=d.verification,
                    recorded_at=datetime.now(timezone.utc),
                )
            )

    db.commit()
    db.refresh(d)

    # اعلان به کاربران علاقه‌مند (خطای ارسال نباید API را از کار بیندازد)
    if payload.status == DiscountStatus.ACTIVE and previous_status != DiscountStatus.ACTIVE:
        try:
            from app.services.notifier import notify_users_for_discount

            notify_users_for_discount(db, d)
        except Exception:  # noqa: BLE001
            import logging

            logging.getLogger("shekar.push").exception("push notify failed")

    return _to_out(d)


@router.delete("/discounts/{discount_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_discount(
    discount_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_editor),
) -> None:
    d = db.get(Discount, discount_id)
    if d is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="تخفیف یافت نشد")
    db.delete(d)
    db.commit()


@router.post("/prices", response_model=PriceRecordOut, status_code=status.HTTP_201_CREATED)
def record_price(
    payload: PriceRecordIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_editor),
) -> PriceRecord:
    if db.get(Product, payload.product_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="محصول یافت نشد")
    if db.get(Store, payload.store_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="فروشگاه یافت نشد")

    previous = (
        db.execute(
            select(PriceRecord)
            .where(
                PriceRecord.product_id == payload.product_id,
                PriceRecord.store_id == payload.store_id,
                PriceRecord.branch_id == payload.branch_id,
            )
            .order_by(PriceRecord.recorded_at.desc())
            .limit(1)
        )
        .scalars()
        .first()
    )
    record = PriceRecord(
        product_id=payload.product_id,
        store_id=payload.store_id,
        branch_id=payload.branch_id,
        price=payload.price,
        previous_price=previous.price if previous else None,
        recorded_at=payload.recorded_at or datetime.now(timezone.utc),
        source=payload.source,
        verification=payload.verification,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.get("/products/{product_id}/price-history", response_model=list[PriceHistoryPoint])
def price_history(product_id: int, db: Session = Depends(get_db)) -> list[PriceHistoryPoint]:
    if db.get(Product, product_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="محصول یافت نشد")
    rows = (
        db.execute(
            select(PriceRecord)
            .where(PriceRecord.product_id == product_id)
            .order_by(PriceRecord.recorded_at.asc())
        )
        .scalars()
        .all()
    )
    store_names = {s.id: s.name for s in db.query(Store).all()}
    return [
        PriceHistoryPoint(
            recorded_at=r.recorded_at,
            price=r.price,
            store_id=r.store_id,
            store_name=store_names.get(r.store_id, ""),
            verification=r.verification,
        )
        for r in rows
    ]


@router.get("/products/{product_id}/prices", response_model=list[PriceRecordOut])
def current_prices(product_id: int, db: Session = Depends(get_db)) -> list[PriceRecord]:
    """آخرین قیمت ثبت‌شده هر فروشگاه برای یک محصول (مبنای مقایسه بین فروشگاه‌ها)."""
    if db.get(Product, product_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="محصول یافت نشد")
    rows = (
        db.execute(
            select(PriceRecord)
            .where(PriceRecord.product_id == product_id)
            .order_by(PriceRecord.recorded_at.desc())
        )
        .scalars()
        .all()
    )
    seen: dict[tuple, PriceRecord] = {}
    for r in rows:
        key = (r.store_id, r.branch_id)
        if key not in seen:
            seen[key] = r
    return list(seen.values())
