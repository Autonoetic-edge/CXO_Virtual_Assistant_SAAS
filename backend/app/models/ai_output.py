"""AI Output model"""
from sqlalchemy import Column, String, DateTime, ForeignKey, Enum
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base
import uuid
import enum


class ValidationStatus(str, enum.Enum):
    """Validation status enumeration"""
    PASS = "pass"
    WARN = "warn"
    FAIL = "fail"


class AIOutput(Base):
    """AI-generated outputs for products"""
    __tablename__ = "ai_outputs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False, index=True)

    workflow_run_id = Column(String, nullable=False, index=True)
    node = Column(String, nullable=False)  # Which node produced this output

    # AI-generated content
    content = Column(JSONB, nullable=False)  # title, bullets, description, attributes

    # Validation
    validation_status = Column(Enum(ValidationStatus), nullable=True, index=True)
    validation_errors = Column(JSONB, nullable=True)

    # Provenance
    llm_provider = Column(String, nullable=True)
    llm_model = Column(String, nullable=True)
    prompt_hash = Column(String, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    product = relationship("Product", back_populates="ai_outputs")

    def __repr__(self):
        return f"<AIOutput {self.workflow_run_id}/{self.node}>"
