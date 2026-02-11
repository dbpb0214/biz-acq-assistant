"""
Pydantic schemas for request/response validation.
"""
from pydantic import BaseModel, HttpUrl, Field
from typing import Optional, List
from datetime import datetime
from decimal import Decimal


# Request schemas
class URLExtractionRequest(BaseModel):
    """Request to extract business data from URL."""
    url: str = Field(..., description="URL of the business listing")


class ManualBusinessRequest(BaseModel):
    """Request to manually add a business."""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    industry: Optional[str] = None
    location: Optional[str] = None
    website_url: Optional[str] = None
    asking_price: Optional[float] = None

    # Financial data
    annual_revenue: Optional[float] = None
    monthly_revenue: Optional[float] = None
    ebitda: Optional[float] = None
    net_profit: Optional[float] = None
    profit_margin: Optional[float] = None

    # Business details
    employees_count: Optional[int] = None
    years_in_business: Optional[int] = None
    business_model: Optional[str] = None
    customer_count: Optional[int] = None
    owner_hours_per_week: Optional[float] = None


# Response schemas
class FinancialMetricResponse(BaseModel):
    """Financial metrics data."""
    annual_revenue: Optional[float]
    monthly_revenue: Optional[float]
    revenue_growth_rate: Optional[float]
    ebitda: Optional[float]
    net_profit: Optional[float]
    profit_margin: Optional[float]
    monthly_cash_flow: Optional[float]
    annual_cash_flow: Optional[float]
    fiscal_year: Optional[int]

    class Config:
        from_attributes = True


class BusinessDetailResponse(BaseModel):
    """Business details data."""
    employees_count: Optional[int]
    years_in_business: Optional[int]
    business_model: Optional[str]
    customer_count: Optional[int]
    owner_hours_per_week: Optional[float]

    class Config:
        from_attributes = True


class BusinessResponse(BaseModel):
    """Complete business data."""
    id: int
    name: str
    description: Optional[str]
    industry: Optional[str]
    location: Optional[str]
    website_url: Optional[str]
    asking_price: Optional[float]
    source_type: Optional[str]
    is_active: bool
    created_at: datetime

    # Related data
    financial_metrics: Optional[FinancialMetricResponse] = None
    business_details: Optional[BusinessDetailResponse] = None

    class Config:
        from_attributes = True


class ExtractionResponse(BaseModel):
    """Response from URL extraction."""
    status: str = Field(..., description="success, partial, or failed")
    business_id: Optional[int] = None
    business: Optional[BusinessResponse] = None
    warnings: List[str] = []
    error: Optional[str] = None


class BusinessListResponse(BaseModel):
    """List of businesses."""
    businesses: List[BusinessResponse]
    total: int


class ComparisonResponse(BaseModel):
    """Business comparison data."""
    id: int
    name: str
    industry: Optional[str]
    asking_price: Optional[float]
    annual_revenue: Optional[float]
    profit_margin: Optional[float]
    ebitda: Optional[float]
    employees: Optional[int]
    years_in_business: Optional[int]


class StatisticsResponse(BaseModel):
    """Database statistics."""
    total_businesses: int
    avg_asking_price: float
    avg_annual_revenue: float
