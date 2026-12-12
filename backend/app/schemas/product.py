from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CategoryIn(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    slug: str = Field(min_length=1, max_length=128, pattern=r"^[a-z0-9-]+$")
    parent_id: int | None = None
    icon: str | None = None
    is_active: bool = True


class CategoryOut(CategoryIn):
    model_config = ConfigDict(from_attributes=True)

    id: int


class ProductIn(BaseModel):
    name: str = Field(min_length=1, max_length=256)
    english_name: str | None = None
    brand: str | None = None
    category_id: int | None = None
    image_url: str | None = None
    barcode: str | None = None
    weight: float | None = Field(default=None, gt=0)
    volume: float | None = Field(default=None, gt=0)
    unit: str | None = None
    description: str | None = None
    is_active: bool = True


class ProductOut(ProductIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    merged_into_id: int | None = None
    created_at: datetime


class ProductMergeIn(BaseModel):
    target_id: int = Field(gt=0)
