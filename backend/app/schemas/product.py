"""Product schemas"""
from pydantic import BaseModel, UUID4
from datetime import datetime
from typing import Optional, List, Dict, Any
from app.models.product import ProductStatus


class VariantBase(BaseModel):
    sku: str
    price: Optional[float] = None
    inventory_qty: Optional[int] = None
    attributes: Optional[Dict[str, Any]] = None


class VariantCreate(VariantBase):
    pass


class Variant(VariantBase):
    id: UUID4
    product_id: UUID4
    created_at: datetime

    class Config:
        from_attributes = True


class MediaBase(BaseModel):
    s3_key: str
    mime_type: Optional[str] = None
    position: int = 0


class Media(MediaBase):
    id: UUID4
    product_id: UUID4
    created_at: datetime

    class Config:
        from_attributes = True


class ProductBase(BaseModel):
    sku: str
    title: Optional[str] = None
    brand: Optional[str] = None
    category_id: Optional[str] = None
    meta: Optional[Dict[str, Any]] = None


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    title: Optional[str] = None
    brand: Optional[str] = None
    category_id: Optional[str] = None
    meta: Optional[Dict[str, Any]] = None


class Product(ProductBase):
    id: UUID4
    shop_id: UUID4
    status: ProductStatus
    created_at: datetime
    updated_at: datetime
    variants: List[Variant] = []
    media: List[Media] = []

    class Config:
        from_attributes = True


class ProductListResponse(BaseModel):
    data: List[Product]
    total: int
    page: int
    limit: int
