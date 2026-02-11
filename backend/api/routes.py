"""
FastAPI routes for the Business Acquisition Assistant API.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from backend.db.database import get_db
from backend.services.extraction_service import extract_from_url, ExtractionError, validate_extraction
from backend.services.database_service import DatabaseService
from .schemas import (
    URLExtractionRequest,
    ManualBusinessRequest,
    ExtractionResponse,
    BusinessResponse,
    BusinessListResponse,
    ComparisonResponse,
    StatisticsResponse,
    FinancialMetricResponse,
    BusinessDetailResponse
)

router = APIRouter(prefix="/api/v1")


@router.post("/businesses/extract", response_model=ExtractionResponse)
async def extract_business_from_url(
    request: URLExtractionRequest,
    db: Session = Depends(get_db)
):
    """
    Extract business data from a URL and save to database.

    This endpoint:
    1. Fetches the URL content
    2. Uses GPT-4 or Ollama to extract structured data
    3. Validates the extraction
    4. Saves to PostgreSQL
    """
    try:
        # Extract data from URL
        extracted_data, raw_html, raw_text, status = extract_from_url(request.url)

        # Validate extraction
        is_valid, warnings = validate_extraction(extracted_data)

        if not is_valid:
            return ExtractionResponse(
                status="failed",
                warnings=warnings,
                error="Extraction failed validation"
            )

        # Save to database
        db_service = DatabaseService(db)
        business = db_service.create_business_from_extraction(
            extracted_data=extracted_data,
            raw_html=raw_html,
            raw_text=raw_text,
            source_url=request.url,
            extraction_status=status
        )

        # Prepare response
        financial = business.financial_metrics[0] if business.financial_metrics else None
        details = business.business_details

        business_response = BusinessResponse(
            id=business.id,
            name=business.name,
            description=business.description,
            industry=business.industry,
            location=business.location,
            website_url=business.website_url,
            asking_price=float(business.asking_price) if business.asking_price else None,
            source_type=business.source_type,
            is_active=business.is_active,
            created_at=business.created_at,
            financial_metrics=FinancialMetricResponse.from_orm(financial) if financial else None,
            business_details=BusinessDetailResponse.from_orm(details) if details else None
        )

        return ExtractionResponse(
            status=status,
            business_id=business.id,
            business=business_response,
            warnings=warnings
        )

    except ExtractionError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.post("/businesses/manual", response_model=BusinessResponse)
async def create_manual_business(
    request: ManualBusinessRequest,
    db: Session = Depends(get_db)
):
    """
    Manually add a business to the database.

    Use this endpoint when you have business data from sources that
    can't be automatically extracted (private listings, offline sources, etc.)
    """
    try:
        db_service = DatabaseService(db)
        business = db_service.create_business_manual(request.dict())

        financial = business.financial_metrics[0] if business.financial_metrics else None
        details = business.business_details

        return BusinessResponse(
            id=business.id,
            name=business.name,
            description=business.description,
            industry=business.industry,
            location=business.location,
            website_url=business.website_url,
            asking_price=float(business.asking_price) if business.asking_price else None,
            source_type=business.source_type,
            is_active=business.is_active,
            created_at=business.created_at,
            financial_metrics=FinancialMetricResponse.from_orm(financial) if financial else None,
            business_details=BusinessDetailResponse.from_orm(details) if details else None
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/businesses", response_model=BusinessListResponse)
async def list_businesses(
    industry: Optional[str] = Query(None, description="Filter by industry"),
    min_revenue: Optional[float] = Query(None, description="Minimum annual revenue"),
    max_price: Optional[float] = Query(None, description="Maximum asking price"),
    sort_by: str = Query("created_at", description="Field to sort by"),
    ascending: bool = Query(False, description="Sort ascending if true"),
    limit: int = Query(100, le=500, description="Maximum results"),
    db: Session = Depends(get_db)
):
    """
    List businesses with optional filters and sorting.

    Filters:
    - industry: Filter by industry category
    - min_revenue: Minimum annual revenue
    - max_price: Maximum asking price

    Sorting:
    - sort_by: Field to sort by (created_at, asking_price, name, etc.)
    - ascending: Sort direction
    """
    try:
        db_service = DatabaseService(db)
        businesses = db_service.list_businesses(
            industry=industry,
            min_revenue=min_revenue,
            max_price=max_price,
            sort_by=sort_by,
            ascending=ascending,
            limit=limit
        )

        business_responses = []
        for business in businesses:
            financial = business.financial_metrics[0] if business.financial_metrics else None
            details = business.business_details

            business_responses.append(BusinessResponse(
                id=business.id,
                name=business.name,
                description=business.description,
                industry=business.industry,
                location=business.location,
                website_url=business.website_url,
                asking_price=float(business.asking_price) if business.asking_price else None,
                source_type=business.source_type,
                is_active=business.is_active,
                created_at=business.created_at,
                financial_metrics=FinancialMetricResponse.from_orm(financial) if financial else None,
                business_details=BusinessDetailResponse.from_orm(details) if details else None
            ))

        return BusinessListResponse(
            businesses=business_responses,
            total=len(business_responses)
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/businesses/{business_id}", response_model=BusinessResponse)
async def get_business(
    business_id: int,
    db: Session = Depends(get_db)
):
    """Get detailed information about a specific business."""
    try:
        db_service = DatabaseService(db)
        business = db_service.get_business(business_id)

        if not business:
            raise HTTPException(status_code=404, detail="Business not found")

        financial = business.financial_metrics[0] if business.financial_metrics else None
        details = business.business_details

        return BusinessResponse(
            id=business.id,
            name=business.name,
            description=business.description,
            industry=business.industry,
            location=business.location,
            website_url=business.website_url,
            asking_price=float(business.asking_price) if business.asking_price else None,
            source_type=business.source_type,
            is_active=business.is_active,
            created_at=business.created_at,
            financial_metrics=FinancialMetricResponse.from_orm(financial) if financial else None,
            business_details=BusinessDetailResponse.from_orm(details) if details else None
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/businesses/compare/multiple", response_model=List[ComparisonResponse])
async def compare_businesses(
    ids: str = Query(..., description="Comma-separated business IDs"),
    db: Session = Depends(get_db)
):
    """
    Compare multiple businesses side-by-side.

    Example: /businesses/compare/multiple?ids=1,2,3
    """
    try:
        business_ids = [int(id.strip()) for id in ids.split(",")]

        db_service = DatabaseService(db)
        comparison_data = db_service.compare_businesses(business_ids)

        return [ComparisonResponse(**data) for data in comparison_data]

    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid business IDs format")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/statistics", response_model=StatisticsResponse)
async def get_statistics(db: Session = Depends(get_db)):
    """Get overall statistics about businesses in the database."""
    try:
        db_service = DatabaseService(db)
        stats = db_service.get_business_statistics()
        return StatisticsResponse(**stats)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
