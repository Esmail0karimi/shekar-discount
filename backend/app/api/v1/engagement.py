"""علاقه‌مندی‌های همگام‌شده و اشتراک اعلان‌های Web Push."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.engagement import Favorite, PushSubscription
from app.models.user import User
from app.schemas.engagement import (
    FavoriteIn,
    FavoriteOut,
    FavoriteSyncIn,
    PushSubscribeIn,
    PushUnsubscribeIn,
)
from app.services.notifier import get_public_key

router = APIRouter()


# ---------------------------------------------------------------- علاقه‌مندی


@router.get("/favorites", response_model=list[FavoriteOut])
def list_favorites(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[Favorite]:
    return db.execute(
        select(Favorite).where(Favorite.user_id == user.id).order_by(Favorite.created_at.desc())
    ).scalars().all()


@router.post("/favorites", response_model=FavoriteOut, status_code=status.HTTP_201_CREATED)
def add_favorite(
    payload: FavoriteIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Favorite:
    existing = db.execute(
        select(Favorite).where(
            Favorite.user_id == user.id,
            Favorite.kind == payload.kind,
            Favorite.target_id == payload.target_id,
        )
    ).scalar_one_or_none()
    if existing:
        return existing
    favorite = Favorite(
        user_id=user.id, kind=payload.kind, target_id=payload.target_id, label=payload.label
    )
    db.add(favorite)
    db.commit()
    db.refresh(favorite)
    return favorite


@router.post("/favorites/sync", response_model=list[FavoriteOut])
def sync_favorites(
    payload: FavoriteSyncIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[Favorite]:
    """همگام‌سازی علاقه‌مندی‌های محلی مرورگر هنگام ورود کاربر."""
    for item in payload.items:
        exists = db.execute(
            select(Favorite).where(
                Favorite.user_id == user.id,
                Favorite.kind == item.kind,
                Favorite.target_id == item.target_id,
            )
        ).scalar_one_or_none()
        if exists is None:
            db.add(
                Favorite(
                    user_id=user.id, kind=item.kind, target_id=item.target_id, label=item.label
                )
            )
    db.commit()
    return db.execute(
        select(Favorite).where(Favorite.user_id == user.id).order_by(Favorite.created_at.desc())
    ).scalars().all()


@router.delete("/favorites/{favorite_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_favorite(
    favorite_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    favorite = db.get(Favorite, favorite_id)
    if favorite is None or favorite.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="مورد یافت نشد")
    db.delete(favorite)
    db.commit()


# ---------------------------------------------------------------- اعلان‌ها (Web Push)


@router.get("/push/public-key")
def push_public_key() -> dict:
    return {"public_key": get_public_key()}


@router.post("/push/subscribe", status_code=status.HTTP_201_CREATED)
def push_subscribe(
    payload: PushSubscribeIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    sub = db.execute(
        select(PushSubscription).where(PushSubscription.endpoint == payload.endpoint)
    ).scalar_one_or_none()
    if sub is None:
        sub = PushSubscription(
            endpoint=payload.endpoint,
            p256dh=payload.keys.p256dh,
            auth=payload.keys.auth,
            user_id=user.id,
        )
        db.add(sub)
    else:
        sub.user_id = user.id  # اشتراک به کاربر واردشده متصل می‌شود
    db.commit()
    return {"status": "subscribed"}


@router.post("/push/unsubscribe", status_code=status.HTTP_204_NO_CONTENT)
def push_unsubscribe(
    payload: PushUnsubscribeIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    sub = db.execute(
        select(PushSubscription).where(
            PushSubscription.endpoint == payload.endpoint,
            PushSubscription.user_id == user.id,
        )
    ).scalar_one_or_none()
    if sub:
        db.delete(sub)
        db.commit()
