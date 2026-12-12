from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_editor
from app.models.product import Category, Product
from app.models.user import User
from app.schemas.product import CategoryIn, CategoryOut, ProductIn, ProductMergeIn, ProductOut

router = APIRouter()


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(db: Session = Depends(get_db)) -> list[Category]:
    return db.execute(
        select(Category).where(Category.is_active.is_(True)).order_by(Category.name)
    ).scalars().all()


@router.post("/categories", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_editor),
) -> Category:
    if db.query(Category).filter(Category.slug == payload.slug).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="اسلاگ تکراری است")
    category = Category(**payload.model_dump())
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


@router.patch("/categories/{category_id}", response_model=CategoryOut)
def update_category(
    category_id: int,
    payload: CategoryIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_editor),
) -> Category:
    category = db.get(Category, category_id)
    if category is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="دسته‌بندی یافت نشد")
    if payload.slug != category.slug:
        clash = db.query(Category).filter(Category.slug == payload.slug).first()
        if clash:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="اسلاگ تکراری است")
    if payload.parent_id == category_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="دسته نمی‌تواند والد خودش باشد"
        )
    for key, value in payload.model_dump().items():
        setattr(category, key, value)
    db.commit()
    db.refresh(category)
    return category


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
    category_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_editor),
) -> None:
    """حذف منطقی: دسته غیرفعال می‌شود تا محصولاتش حذف نشوند."""
    category = db.get(Category, category_id)
    if category is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="دسته‌بندی یافت نشد")
    category.is_active = False
    db.commit()


@router.get("/products", response_model=list[ProductOut])
def list_products(
    q: str | None = Query(None, max_length=256),
    brand: str | None = Query(None, max_length=128),
    category_id: int | None = Query(None),
    active_only: bool = Query(True),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[Product]:
    stmt = select(Product)
    if active_only:
        stmt = stmt.where(Product.is_active.is_(True), Product.merged_into_id.is_(None))
    if q:
        stmt = stmt.where(Product.name.contains(q))
    if brand:
        stmt = stmt.where(Product.brand == brand)
    if category_id:
        stmt = stmt.where(Product.category_id == category_id)
    return db.execute(stmt.order_by(Product.name).limit(limit)).scalars().all()


@router.get("/products/{product_id}", response_model=ProductOut)
def get_product(product_id: int, db: Session = Depends(get_db)) -> Product:
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="محصول یافت نشد")
    return product


@router.post("/products", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_editor),
) -> Product:
    product = Product(**payload.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


@router.patch("/products/{product_id}", response_model=ProductOut)
def update_product(
    product_id: int,
    payload: ProductIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_editor),
) -> Product:
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="محصول یافت نشد")
    for key, value in payload.model_dump().items():
        setattr(product, key, value)
    db.commit()
    db.refresh(product)
    return product


@router.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_editor),
) -> None:
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="محصول یافت نشد")
    product.is_active = False
    db.commit()


@router.get("/products/{product_id}/insights")
def product_insights(product_id: int, db: Session = Depends(get_db)) -> dict:
    """آمار مقایسه، روند قیمت و داوری تخفیف‌های فعال (واقعی/تبلیغاتی)."""
    from app.services.insights import compute_insights

    result = compute_insights(db, product_id)
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="محصول یافت نشد")
    return result


@router.post("/products/{product_id}/merge", response_model=ProductOut)
def merge_product(
    product_id: int,
    payload: ProductMergeIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_editor),
) -> Product:
    """ادغام محصول تکراری: همه تخفیف‌ها و قیمت‌ها به محصول مقصد منتقل می‌شوند."""
    from app.models.discount import Discount, PriceRecord

    if product_id == payload.target_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="محصول نمی‌تواند با خودش ادغام شود")
    source = db.get(Product, product_id)
    target = db.get(Product, payload.target_id)
    if source is None or target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="محصول یافت نشد")
    if source.merged_into_id is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="این محصول قبلاً ادغام شده است")

    db.query(Discount).filter(Discount.product_id == product_id).update(
        {"product_id": payload.target_id}, synchronize_session=False
    )
    db.query(PriceRecord).filter(PriceRecord.product_id == product_id).update(
        {"product_id": payload.target_id}, synchronize_session=False
    )
    source.merged_into_id = payload.target_id
    source.is_active = False
    db.commit()
    db.refresh(target)
    return target
