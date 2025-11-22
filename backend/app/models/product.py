"""Product-related models"""
from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Float, Enum, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base
import uuid
import enum


class ProductStatus(str, enum.Enum):
    """Product status enumeration"""
    DRAFT = "draft"
    ENRICHED = "enriched"
    VALIDATED = "validated"
    PUBLISHED = "published"


class RawProduct(Base):
    """Raw product data from Shopify or other sources"""
    __tablename__ = "raw_products"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    shop_id = Column(UUID(as_uuid=True), ForeignKey("shops.id"), nullable=False, index=True)
    external_id = Column(String, nullable=True, index=True)  # Shopify product ID
    payload = Column(JSONB, nullable=False)  # Store-original product JSON
    fetched_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    shop = relationship("Shop", back_populates="raw_products")

    def __repr__(self):
        return f"<RawProduct {self.id}>"


class Product(Base):
    """Normalized product model"""
    __tablename__ = "products"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    shop_id = Column(UUID(as_uuid=True), ForeignKey("shops.id"), nullable=False, index=True)
    raw_product_id = Column(UUID(as_uuid=True), ForeignKey("raw_products.id"), nullable=True, index=True)

    # Core product fields
    sku = Column(String, nullable=False, index=True)
    title = Column(String, nullable=True)
    brand = Column(String, nullable=True, index=True)
    category_id = Column(String, nullable=True, index=True)
    status = Column(Enum(ProductStatus), default=ProductStatus.DRAFT, nullable=False, index=True)

    # Flexible attributes
    meta = Column(JSONB, nullable=True)  # Additional attributes

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    shop = relationship("Shop", back_populates="products")
    variants = relationship("Variant", back_populates="product", cascade="all, delete-orphan")
    media = relationship("Media", back_populates="product", cascade="all, delete-orphan")
    ai_outputs = relationship("AIOutput", back_populates="product", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Product {self.sku}>"


class Variant(Base):
    """Product variant model"""
    __tablename__ = "variants"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False, index=True)

    sku = Column(String, nullable=False, index=True)
    price = Column(Float, nullable=True)
    inventory_qty = Column(Integer, nullable=True)

    # Variant-specific attributes (e.g., size, color)
    attributes = Column(JSONB, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    product = relationship("Product", back_populates="variants")

    def __repr__(self):
        return f"<Variant {self.sku}>"


class Media(Base):
    """Product media (images, videos) model"""
    __tablename__ = "media"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False, index=True)

    s3_key = Column(String, nullable=False)
    mime_type = Column(String, nullable=True)
    checksum = Column(String, nullable=True)
    position = Column(Integer, default=0)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    product = relationship("Product", back_populates="media")

    def __repr__(self):
        return f"<Media {self.s3_key}>"
