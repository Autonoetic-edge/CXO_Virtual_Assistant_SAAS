"""Brand Configuration model"""
from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base
import uuid


class BrandConfig(Base):
    """Brand-specific configuration and rules"""
    __tablename__ = "brand_configs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    shop_id = Column(UUID(as_uuid=True), ForeignKey("shops.id"), nullable=False, index=True)

    brand_name = Column(String, nullable=False, index=True)

    # Brand-specific rules (mapping, validation, etc.)
    rules = Column(JSONB, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    shop = relationship("Shop", back_populates="brand_configs")

    def __repr__(self):
        return f"<BrandConfig {self.brand_name}>"
