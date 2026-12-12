from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_admin, require_editor
from app.models.store import Branch, Store
from app.models.user import User
from app.schemas.store import BranchIn, BranchOut, StoreDetailOut, StoreIn, StoreOut

router = APIRouter()


def _branch_count(db: Session, store_id: int) -> int:
    return (
        db.execute(
            select(func.count()).select_from(Branch).where(
                Branch.store_id == store_id, Branch.is_active.is_(True)
            )
        ).scalar_one()
    )


def _store_out(db: Session, store: Store) -> StoreOut:
    out = StoreOut.model_validate(store)
    out.branch_count = _branch_count(db, store.id)
    return out


@router.get("/stores", response_model=list[StoreOut])
def list_stores(
    active_only: bool = Query(True),
    q: str | None = Query(None, max_length=128),
    db: Session = Depends(get_db),
) -> list[StoreOut]:
    stmt = select(Store)
    if active_only:
        stmt = stmt.where(Store.is_active.is_(True))
    if q:
        stmt = stmt.where(Store.name.contains(q))
    stores = db.execute(stmt.order_by(Store.name)).scalars().all()
    return [_store_out(db, s) for s in stores]


@router.get("/stores/{store_id}", response_model=StoreDetailOut)
def get_store(store_id: int, db: Session = Depends(get_db)) -> StoreDetailOut:
    store = db.get(Store, store_id)
    if store is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="فروشگاه یافت نشد")
    detail = StoreDetailOut.model_validate(store)
    detail.branch_count = sum(1 for b in detail.branches if b.is_active)
    return detail


@router.post("/stores", response_model=StoreOut, status_code=status.HTTP_201_CREATED)
def create_store(
    payload: StoreIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> StoreOut:
    exists = db.query(Store).filter((Store.name == payload.name) | (Store.slug == payload.slug)).first()
    if exists:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="نام یا اسلاگ تکراری است")
    store = Store(**payload.model_dump())
    db.add(store)
    db.commit()
    db.refresh(store)
    return _store_out(db, store)


@router.patch("/stores/{store_id}", response_model=StoreOut)
def update_store(
    store_id: int,
    payload: StoreIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_editor),
) -> StoreOut:
    store = db.get(Store, store_id)
    if store is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="فروشگاه یافت نشد")
    for key, value in payload.model_dump().items():
        setattr(store, key, value)
    db.commit()
    db.refresh(store)
    return _store_out(db, store)


@router.delete("/stores/{store_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_store(
    store_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> None:
    """حذف منطقی: فروشگاه غیرفعال می‌شود."""
    store = db.get(Store, store_id)
    if store is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="فروشگاه یافت نشد")
    store.is_active = False
    db.commit()


@router.post("/stores/{store_id}/branches", response_model=BranchOut, status_code=status.HTTP_201_CREATED)
def create_branch(
    store_id: int,
    payload: BranchIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_editor),
) -> Branch:
    if db.get(Store, store_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="فروشگاه یافت نشد")
    branch = Branch(store_id=store_id, **payload.model_dump())
    db.add(branch)
    db.commit()
    db.refresh(branch)
    return branch


@router.patch("/branches/{branch_id}", response_model=BranchOut)
def update_branch(
    branch_id: int,
    payload: BranchIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_editor),
) -> Branch:
    branch = db.get(Branch, branch_id)
    if branch is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="شعبه یافت نشد")
    for key, value in payload.model_dump().items():
        setattr(branch, key, value)
    db.commit()
    db.refresh(branch)
    return branch


@router.delete("/branches/{branch_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_branch(
    branch_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> None:
    branch = db.get(Branch, branch_id)
    if branch is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="شعبه یافت نشد")
    branch.is_active = False
    db.commit()
