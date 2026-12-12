from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class BranchIn(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    address: str | None = None
    lat: float | None = None
    lng: float | None = None
    phone: str | None = None
    working_hours: str | None = None
    is_active: bool = True


class BranchOut(BranchIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    store_id: int
    created_at: datetime


class StoreIn(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    slug: str = Field(min_length=1, max_length=128, pattern=r"^[a-z0-9-]+$")
    description: str | None = None
    logo_url: str | None = None
    address: str | None = None
    lat: float | None = None
    lng: float | None = None
    phone: str | None = None
    website: str | None = None
    telegram_channel: str | None = None
    social_links: str | None = None
    is_active: bool = True


class StoreOut(StoreIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    last_checked_at: datetime | None = None
    created_at: datetime
    branch_count: int = 0


class StoreDetailOut(StoreOut):
    branches: list[BranchOut] = []


class SourceIn(BaseModel):
    store_id: int
    name: str = Field(min_length=1, max_length=128)
    source_type: str
    url: str | None = None
    connector_key: str | None = None
    # پیکربندی JSON Connector (رشته) — مثل نگاشت فیلدها یا selectorهای CSS
    config: str | None = None
    is_active: bool = True
    interval_minutes: int = Field(default=360, ge=5, le=10080)


class SourceOut(SourceIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    last_checked_at: datetime | None = None
    last_status: str
    last_error: str | None = None
    created_at: datetime
