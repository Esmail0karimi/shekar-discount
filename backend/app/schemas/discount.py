from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.discount import DiscountStatus, VerificationStatus


class DiscountIn(BaseModel):
    name: str = Field(min_length=1, max_length=256)
    product_id: int | None = None
    store_id: int
    branch_id: int | None = None
    old_price: float | None = Field(default=None, gt=0)
    new_price: float | None = Field(default=None, gt=0)
    discount_percent: float | None = Field(default=None, ge=0, le=100)
    start_date: date | None = None
    end_date: date | None = None
    conditions: str | None = None
    purchase_limit: str | None = None
    source_id: int | None = None
    source_url: str | None = None


class DiscountOut(DiscountIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: DiscountStatus
    verification: VerificationStatus
    collected_at: datetime | None = None
    created_at: datetime
    store_name: str | None = None
    branch_name: str | None = None
    product_name: str | None = None
    product_brand: str | None = None
    computed_percent: float | None = None  # درصد محاسبه‌شده از قیمت‌ها


class DiscountStatusIn(BaseModel):
    status: DiscountStatus


class PriceRecordIn(BaseModel):
    product_id: int
    store_id: int
    branch_id: int | None = None
    price: float = Field(gt=0)
    source: str | None = None
    verification: VerificationStatus = VerificationStatus.UNVERIFIED
    recorded_at: datetime | None = None


class PriceRecordOut(PriceRecordIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    previous_price: float | None = None
    created_at: datetime


class PriceHistoryPoint(BaseModel):
    recorded_at: datetime
    price: float
    store_id: int
    store_name: str
    verification: VerificationStatus


class ReviewItemIn(BaseModel):
    title: str = Field(min_length=1, max_length=256)
    payload: str
    image_url: str | None = None
    source_url: str | None = None


class ReviewItemOut(ReviewItemIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    notes: str | None = None
    reviewed_at: datetime | None = None
    reviewed_by: str | None = None
    created_at: datetime


class ReviewDecisionIn(BaseModel):
    decision: str = Field(pattern=r"^(approved|rejected)$")
    notes: str | None = None


class DashboardStats(BaseModel):
    stores: int
    branches: int
    products: int
    active_discounts: int
    expired_discounts: int
    new_discounts_24h: int
    pending_review: int
    sources_total: int
    sources_error: int
    last_collector_run: datetime | None = None
