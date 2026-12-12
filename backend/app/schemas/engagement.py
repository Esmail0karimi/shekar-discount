from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: str = Field(min_length=8, max_length=128)
    full_name: str | None = Field(default=None, max_length=128)


class FavoriteIn(BaseModel):
    kind: str = Field(pattern=r"^(product|discount|store)$")
    target_id: int = Field(gt=0)
    label: str | None = Field(default=None, max_length=256)


class FavoriteSyncIn(BaseModel):
    items: list[FavoriteIn] = Field(max_length=200)


class FavoriteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: str
    target_id: int
    label: str | None = None
    created_at: datetime


class PushKeys(BaseModel):
    p256dh: str = Field(min_length=16)
    auth: str = Field(min_length=8)


class PushSubscribeIn(BaseModel):
    endpoint: str = Field(min_length=20, max_length=1024)
    keys: PushKeys


class PushUnsubscribeIn(BaseModel):
    endpoint: str = Field(min_length=20, max_length=1024)
