"""Shop model"""
from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base
import uuid


class Shop(Base):
    """Shop model - represents a connected merchant store"""
    __tablename__ = "shops"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    owner_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    shopify_domain = Column(String, nullable=False, unique=True, index=True)
    access_token = Column(String, nullable=True)  # Encrypted token
    installed_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    products = relationship("Product", back_populates="shop", cascade="all, delete-orphan")
    raw_products = relationship("RawProduct", back_populates="shop", cascade="all, delete-orphan")
    listing_outputs = relationship("ListingOutput", back_populates="shop", cascade="all, delete-orphan")
    brand_configs = relationship("BrandConfig", back_populates="shop", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Shop {self.shopify_domain}>"
