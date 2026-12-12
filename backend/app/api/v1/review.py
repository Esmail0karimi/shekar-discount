from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_editor
from app.models.review import ReviewItem, ReviewStatus
from app.models.user import User
from app.schemas.discount import ReviewDecisionIn, ReviewItemIn, ReviewItemOut

router = APIRouter()


@router.get("/review-queue", response_model=list[ReviewItemOut])
def list_review_queue(
    status_filter: ReviewStatus | None = ReviewStatus.PENDING,
    db: Session = Depends(get_db),
) -> list[ReviewItem]:
    stmt = select(ReviewItem)
    if status_filter:
        stmt = stmt.where(ReviewItem.status == status_filter)
    return db.execute(stmt.order_by(ReviewItem.created_at.desc())).scalars().all()


@router.post("/review-queue", response_model=ReviewItemOut, status_code=status.HTTP_201_CREATED)
def create_review_item(
    payload: ReviewItemIn,
    db: Session = Depends(get_db),
) -> ReviewItem:
    item = ReviewItem(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.post("/review-queue/{item_id}/decision", response_model=ReviewItemOut)
def decide_review_item(
    item_id: int,
    payload: ReviewDecisionIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_editor),
) -> ReviewItem:
    import json

    from app.models.discount import Discount, DiscountStatus, PriceRecord
    from app.services.pricing import validate_price_pair

    item = db.get(ReviewItem, item_id)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="موردی یافت نشد")
    if item.status != ReviewStatus.PENDING:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="این مورد قبلاً بررسی شده است")
    item.status = (
        ReviewStatus.APPROVED if payload.decision == "approved" else ReviewStatus.REJECTED
    )
    item.notes = payload.notes
    item.reviewed_at = datetime.now(timezone.utc)
    item.reviewed_by = user.username

    # تأیید موارد OCR: در صورت وجود داده تخفیف در payload، ثبت خودکار در انتظار نمایش
    if payload.decision == "approved":
        try:
            data = json.loads(item.payload)
        except (json.JSONDecodeError, TypeError):
            data = {}
        discount_data = data.get("discount") if isinstance(data, dict) else None
        if isinstance(discount_data, dict) and discount_data.get("store_id") and discount_data.get("name"):
            verification, _ = validate_price_pair(
                discount_data.get("old_price"),
                discount_data.get("new_price"),
                discount_data.get("discount_percent"),
            )
            end_date = discount_data.get("end_date")
            discount = Discount(
                name=str(discount_data["name"])[:256],
                store_id=int(discount_data["store_id"]),
                product_id=discount_data.get("product_id"),
                old_price=discount_data.get("old_price"),
                new_price=discount_data.get("new_price"),
                discount_percent=discount_data.get("discount_percent"),
                end_date=date.fromisoformat(end_date) if end_date else None,
                status=DiscountStatus.PENDING,
                verification=verification,
                source_url=discount_data.get("source_url") or item.source_url,
                raw_data=item.payload,
                collected_at=datetime.now(timezone.utc),
            )
            db.add(discount)
            if discount_data.get("product_id") and discount_data.get("new_price"):
                db.add(
                    PriceRecord(
                        product_id=int(discount_data["product_id"]),
                        store_id=int(discount_data["store_id"]),
                        price=float(discount_data["new_price"]),
                        source="review-queue",
                        verification=verification,
                        recorded_at=datetime.now(timezone.utc),
                    )
                )
    db.commit()
    db.refresh(item)
    return item
