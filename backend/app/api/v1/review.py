from datetime import datetime, timezone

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
    db.commit()
    db.refresh(item)
    return item
