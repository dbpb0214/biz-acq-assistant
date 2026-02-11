"""
SQLAlchemy ORM models for the Business Acquisition Assistant.
These models map to the PostgreSQL schema defined in schema.sql.
"""
from sqlalchemy import (
    Column, Integer, String, Text, Numeric, Boolean,
    TIMESTAMP, ForeignKey, Date, UniqueConstraint
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base


class Business(Base):
    """Core business information."""
    __tablename__ = "businesses"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    industry = Column(String(100), index=True)
    location = Column(String(255))
    website_url = Column(String(500), unique=True)
    asking_price = Column(Numeric(15, 2))

    # Timestamps
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

    # Metadata
    source_type = Column(String(50))  # 'url', 'manual', 'screenshot', 'document'
    is_active = Column(Boolean, default=True, index=True)

    # Relationships
    financial_metrics = relationship("FinancialMetric", back_populates="business", cascade="all, delete-orphan")
    business_details = relationship("BusinessDetail", back_populates="business", uselist=False, cascade="all, delete-orphan")
    data_sources = relationship("DataSource", back_populates="business", cascade="all, delete-orphan")
    text_chunks = relationship("TextChunk", back_populates="business", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Business(id={self.id}, name='{self.name}', industry='{self.industry}')>"


class FinancialMetric(Base):
    """Financial metrics for a business. Can have multiple records for different periods."""
    __tablename__ = "financial_metrics"

    id = Column(Integer, primary_key=True, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True)

    # Revenue metrics
    annual_revenue = Column(Numeric(15, 2))
    monthly_revenue = Column(Numeric(15, 2))
    revenue_growth_rate = Column(Numeric(5, 2))

    # Profitability metrics
    ebitda = Column(Numeric(15, 2))
    net_profit = Column(Numeric(15, 2))
    profit_margin = Column(Numeric(5, 2))

    # Cash flow metrics
    monthly_cash_flow = Column(Numeric(15, 2))
    annual_cash_flow = Column(Numeric(15, 2))

    # Valuation metrics
    multiple = Column(Numeric(5, 2))

    # Time period
    fiscal_year = Column(Integer, index=True)
    period_start = Column(Date)
    period_end = Column(Date)

    # Timestamps
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

    # Relationships
    business = relationship("Business", back_populates="financial_metrics")

    __table_args__ = (
        UniqueConstraint('business_id', 'fiscal_year', name='unique_business_period'),
    )

    def __repr__(self):
        return f"<FinancialMetric(business_id={self.business_id}, revenue={self.annual_revenue}, year={self.fiscal_year})>"


class BusinessDetail(Base):
    """Additional operational details for a business (1:1 relationship)."""
    __tablename__ = "business_details"

    id = Column(Integer, primary_key=True, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)

    # Operational details
    employees_count = Column(Integer)
    years_in_business = Column(Integer)
    business_model = Column(String(100))

    # Assets
    inventory_value = Column(Numeric(15, 2))
    equipment_value = Column(Numeric(15, 2))
    real_estate_included = Column(Boolean, default=False)

    # Customer metrics
    customer_count = Column(Integer)
    recurring_revenue_percentage = Column(Numeric(5, 2))

    # Time commitment
    owner_hours_per_week = Column(Numeric(5, 2))

    # Timestamps
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

    # Relationships
    business = relationship("Business", back_populates="business_details")

    def __repr__(self):
        return f"<BusinessDetail(business_id={self.business_id}, employees={self.employees_count})>"


class DataSource(Base):
    """Track where business data came from."""
    __tablename__ = "data_sources"

    id = Column(Integer, primary_key=True, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True)

    source_type = Column(String(50), nullable=False, index=True)  # 'url', 'manual', 'screenshot', 'document'
    source_url = Column(String(500))
    source_file_path = Column(String(500))

    # Extraction metadata
    extracted_at = Column(TIMESTAMP, server_default=func.now())
    extraction_status = Column(String(50))  # 'success', 'partial', 'failed'
    extraction_errors = Column(Text)

    # Raw data storage
    raw_html = Column(Text)
    raw_text = Column(Text)

    # Timestamps
    created_at = Column(TIMESTAMP, server_default=func.now())

    # Relationships
    business = relationship("Business", back_populates="data_sources")
    text_chunks = relationship("TextChunk", back_populates="source", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<DataSource(business_id={self.business_id}, type='{self.source_type}', status='{self.extraction_status}')>"


class TextChunk(Base):
    """Text chunks for RAG (will be expanded in Phase 2)."""
    __tablename__ = "text_chunks"

    id = Column(Integer, primary_key=True, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True)
    source_id = Column(Integer, ForeignKey("data_sources.id", ondelete="CASCADE"))

    chunk_text = Column(Text, nullable=False)
    chunk_index = Column(Integer)
    chunk_type = Column(String(50))  # 'description', 'financials', 'risks', etc.

    # Timestamps
    created_at = Column(TIMESTAMP, server_default=func.now())

    # Relationships
    business = relationship("Business", back_populates="text_chunks")
    source = relationship("DataSource", back_populates="text_chunks")

    __table_args__ = (
        UniqueConstraint('business_id', 'source_id', 'chunk_index', name='unique_chunk'),
    )

    def __repr__(self):
        return f"<TextChunk(business_id={self.business_id}, type='{self.chunk_type}', index={self.chunk_index})>"
