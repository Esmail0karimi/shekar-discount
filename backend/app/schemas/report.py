from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CollectorRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source_id: int
    source_name: str | None = None
    store_name: str | None = None
    started_at: datetime
    finished_at: datetime | None = None
    status: str
    found_count: int
    new_count: int
    error: str | None = None


class StoreDiscountCount(BaseModel):
    store_id: int
    store_name: str
    active_discounts: int
    total_discounts: int


class ProductDiscountCount(BaseModel):
    product_id: int
    product_name: str
    brand: str | None = None
    active_discounts: int
    min_price: float | None = None


class ReportOut(BaseModel):
    generated_at: datetime
    totals: dict[str, int]
    per_store: list[StoreDiscountCount]
    top_products: list[ProductDiscountCount]
    recent_runs: list[CollectorRunOut]
    unverified_discounts: int
