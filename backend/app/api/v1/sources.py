from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_admin, require_editor
from app.models.source import DiscountSource, SourceStatus, SourceType
from app.models.store import Store
from app.models.user import User
from app.schemas.store import SourceIn, SourceOut

router = APIRouter()


@router.get("/sources", response_model=list[SourceOut])
def list_sources(store_id: int | None = None, db: Session = Depends(get_db)) -> list[DiscountSource]:
    stmt = select(DiscountSource)
    if store_id:
        stmt = stmt.where(DiscountSource.store_id == store_id)
    return db.execute(stmt.order_by(DiscountSource.id)).scalars().all()


@router.post("/sources", response_model=SourceOut, status_code=status.HTTP_201_CREATED)
def create_source(
    payload: SourceIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_editor),
) -> DiscountSource:
    if db.get(Store, payload.store_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="فروشگاه یافت نشد")
    try:
        source_type = SourceType(payload.source_type)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="نوع منبع نامعتبر است")
    data = payload.model_dump()
    data.pop("source_type", None)
    source = DiscountSource(**data, source_type=source_type)
    db.add(source)
    db.commit()
    db.refresh(source)
    return source


@router.patch("/sources/{source_id}", response_model=SourceOut)
def update_source(
    source_id: int,
    payload: SourceIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_editor),
) -> DiscountSource:
    source = db.get(DiscountSource, source_id)
    if source is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="منبع یافت نشد")
    try:
        source_type = SourceType(payload.source_type)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="نوع منبع نامعتبر است")
    data = payload.model_dump()
    data.pop("source_type", None)
    for key, value in data.items():
        setattr(source, key, value)
    source.source_type = source_type
    db.commit()
    db.refresh(source)
    return source


@router.delete("/sources/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_source(
    source_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> None:
    source = db.get(DiscountSource, source_id)
    if source is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="منبع یافت نشد")
    source.is_active = False
    source.last_status = SourceStatus.DISABLED
    db.commit()


@router.post("/sources/{source_id}/check", response_model=SourceOut)
def run_source_check(
    source_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_editor),
) -> DiscountSource:
    """اجرای دستی یک Connector برای این منبع."""
    from app.collectors.registry import run_source

    source = db.get(DiscountSource, source_id)
    if source is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="منبع یافت نشد")
    try:
        run_source(db, source)
    except Exception as exc:  # خطای Connector نباید کل API را از کار بیندازد
        source.last_status = SourceStatus.ERROR
        source.last_error = str(exc)[:2000]
        source.last_checked_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(source)
        return source
    db.refresh(source)
    return source
