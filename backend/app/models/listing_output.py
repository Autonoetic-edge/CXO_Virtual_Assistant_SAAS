"""Listing Output model"""
from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Enum
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base
import uuid
import enum


class Marketplace(str, enum.Enum):
    """Marketplace enumeration"""
    AMAZON = "amazon"
    FLIPKART = "flipkart"


class OutputFormat(str, enum.Enum):
    """Output format enumeration"""
    CSV = "csv"
    XLSX = "xlsx"


class OutputStatus(str, enum.Enum):
    """Output status enumeration"""
    PENDING = "pending"
    READY = "ready"
    FAILED = "failed"


class ListingOutput(Base):
    """Generated listing output files"""
    __tablename__ = "listing_outputs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    shop_id = Column(UUID(as_uuid=True), ForeignKey("shops.id"), nullable=False, index=True)

    marketplace = Column(Enum(Marketplace), nullable=False, index=True)
    format = Column(Enum(OutputFormat), nullable=False)

    s3_key = Column(String, nullable=True)
    file_size = Column(Integer, nullable=True)
    status = Column(Enum(OutputStatus), default=OutputStatus.PENDING, nullable=False, index=True)

    # Metadata
    meta = Column(JSONB, nullable=True)  # CSV headers mapping, product count, etc.
    error_message = Column(String, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    shop = relationship("Shop", back_populates="listing_outputs")

    def __repr__(self):
        return f"<ListingOutput {self.marketplace}/{self.format}>"
