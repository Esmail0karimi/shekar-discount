from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_admin, require_editor
from app.core.security import hash_password
from app.models.discount import Discount, DiscountStatus, PriceRecord, VerificationStatus
from app.models.product import Product
from app.models.source import CollectorRun, DiscountSource
from app.models.store import Store
from app.models.user import User, UserRole
from app.schemas.auth import UserCreate, UserOut, UserUpdate
from app.schemas.discount import DashboardStats
from app.schemas.report import (
    CollectorRunOut,
    ProductDiscountCount,
    ReportOut,
    StoreDiscountCount,
)
from app.services.stats import get_dashboard_stats

router = APIRouter()


@router.get("/admin/stats", response_model=DashboardStats)
def admin_stats(
    db: Session = Depends(get_db),
    _: User = Depends(require_editor),
) -> DashboardStats:
    return get_dashboard_stats(db)


# ---------------------------------------------------------------- کاربران


@router.get("/admin/users", response_model=list[UserOut])
def list_users(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> list[User]:
    return db.query(User).order_by(User.id).all()


@router.post("/admin/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    current: User = Depends(require_admin),
) -> User:
    if db.query(User).filter(User.username == payload.username).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="نام کاربری تکراری است")
    user = User(
        username=payload.username,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        role=payload.role,
        is_active=payload.is_active,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.patch("/admin/users/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    current: User = Depends(require_admin),
) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="کاربر یافت نشد")

    data = payload.model_dump(exclude_unset=True)

    # محافظ در برابر از دست دادن دسترسی خود مدیر
    if user.id == current.id:
        if data.get("is_active") is False:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="نمی‌توانید حساب خودتان را غیرفعال کنید",
            )
        if "role" in data and data["role"] != UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="نمی‌توانید نقش خودتان را تغییر دهید",
            )

    if "password" in data and data["password"]:
        user.password_hash = hash_password(data.pop("password"))
    if "full_name" in data:
        user.full_name = data["full_name"]
    if "role" in data and data["role"] is not None:
        user.role = data["role"]
    if "is_active" in data and data["is_active"] is not None:
        user.is_active = data["is_active"]

    db.commit()
    db.refresh(user)
    return user


# ---------------------------------------------------------------- لاگ اجراهای Collector


@router.get("/collector-runs", response_model=list[CollectorRunOut])
def list_collector_runs(
    source_id: int | None = None,
    limit: int = 30,
    db: Session = Depends(get_db),
    _: User = Depends(require_editor),
) -> list[CollectorRunOut]:
    stmt = select(CollectorRun)
    if source_id:
        stmt = stmt.where(CollectorRun.source_id == source_id)
    runs = db.execute(
        stmt.order_by(CollectorRun.started_at.desc()).limit(min(limit, 200))
    ).scalars().all()

    sources = {s.id: s for s in db.query(DiscountSource).all()}
    stores = {st.id: st.name for st in db.query(Store).all()}
    out: list[CollectorRunOut] = []
    for run in runs:
        item = CollectorRunOut.model_validate(run)
        src = sources.get(run.source_id)
        if src:
            item.source_name = src.name
            item.store_name = stores.get(src.store_id)
        out.append(item)
    return out


# ---------------------------------------------------------------- گزارش‌گیری


@router.get("/admin/reports", response_model=ReportOut)
def admin_reports(
    db: Session = Depends(get_db),
    _: User = Depends(require_editor),
) -> ReportOut:
    now = datetime.now(timezone.utc)

    stores = db.query(Store).all()
    active_by_store: dict[int, int] = {}
    total_by_store: dict[int, int] = {}
    for d in db.execute(
        select(Discount.store_id, Discount.status, func.count()).group_by(
            Discount.store_id, Discount.status
        )
    ).all():
        store_id, d_status, count = d
        total_by_store[store_id] = total_by_store.get(store_id, 0) + count
        if d_status == DiscountStatus.ACTIVE:
            active_by_store[store_id] = count

    per_store = sorted(
        [
            StoreDiscountCount(
                store_id=s.id,
                store_name=s.name,
                active_discounts=active_by_store.get(s.id, 0),
                total_discounts=total_by_store.get(s.id, 0),
            )
            for s in stores
        ],
        key=lambda x: (-x.active_discounts, -x.total_discounts),
    )

    top_rows = db.execute(
        select(
            Discount.product_id,
            func.count().label("cnt"),
            func.min(Discount.new_price).label("min_price"),
        )
        .where(
            Discount.status == DiscountStatus.ACTIVE,
            Discount.product_id.is_not(None),
        )
        .group_by(Discount.product_id)
        .order_by(func.count().desc())
        .limit(10)
    ).all()

    products = {p.id: p for p in db.query(Product).all()}
    top_products = [
        ProductDiscountCount(
            product_id=row.product_id,
            product_name=products[row.product_id].name
            if row.product_id in products
            else f"#{row.product_id}",
            brand=products[row.product_id].brand if row.product_id in products else None,
            active_discounts=row.cnt,
            min_price=row.min_price,
        )
        for row in top_rows
    ]

    runs = db.execute(
        select(CollectorRun).order_by(CollectorRun.started_at.desc()).limit(10)
    ).scalars().all()
    sources = {s.id: s for s in db.query(DiscountSource).all()}
    recent_runs: list[CollectorRunOut] = []
    for run in runs:
        item = CollectorRunOut.model_validate(run)
        src = sources.get(run.source_id)
        if src:
            item.source_name = src.name
        recent_runs.append(item)

    unverified = (
        db.query(func.count(Discount.id))
        .filter(
            Discount.status == DiscountStatus.ACTIVE,
            Discount.verification == VerificationStatus.UNVERIFIED,
        )
        .scalar()
        or 0
    )

    totals = {
        "stores": db.query(func.count(Store.id)).filter(Store.is_active.is_(True)).scalar() or 0,
        "products": db.query(func.count(Product.id))
        .filter(Product.is_active.is_(True), Product.merged_into_id.is_(None))
        .scalar()
        or 0,
        "active_discounts": db.query(func.count(Discount.id))
        .filter(Discount.status == DiscountStatus.ACTIVE)
        .scalar()
        or 0,
        "price_records": db.query(func.count(PriceRecord.id)).scalar() or 0,
        "collector_runs": db.query(func.count(CollectorRun.id)).scalar() or 0,
        "sources": db.query(func.count(DiscountSource.id)).scalar() or 0,
    }

    return ReportOut(
        generated_at=now,
        totals=totals,
        per_store=per_store,
        top_products=top_products,
        recent_runs=recent_runs,
        unverified_discounts=unverified,
    )
