"""
FastAPI routes for the Business Acquisition Assistant API.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, File, UploadFile
from sqlalchemy.orm import Session
from typing import List, Optional
from pathlib import Path
import tempfile
import os

from backend.db.database import get_db
from backend.services.extraction_service import (
    extract_from_url,
    extract_from_screenshot,
    ExtractionError,
    validate_extraction
)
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

    except HTTPException:
        raise
    except ExtractionError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.post("/businesses/extract-screenshot", response_model=ExtractionResponse)
async def extract_business_from_screenshot(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Extract business data from a screenshot using vision model.

    This endpoint:
    1. Accepts an image file (PNG, JPG, etc.)
    2. Uses Ollama vision model (llava) to extract structured data
    3. Validates the extraction
    4. Saves to PostgreSQL

    Great for:
    - Screenshots of business listings
    - Private listings that can't be scraped
    - Bypassing bot protection on listing sites
    """
    temp_file_path = None
    try:
        # Validate file type (check both content_type and file extension)
        valid_extensions = {'.png', '.jpg', '.jpeg', '.webp', '.gif'}
        file_ext = Path(file.filename).suffix.lower() if file.filename else ""

        is_valid_content_type = file.content_type and file.content_type.startswith('image/')
        is_valid_extension = file_ext in valid_extensions

        if not (is_valid_content_type or is_valid_extension):
            raise HTTPException(
                status_code=400,
                detail=f"File must be an image (PNG, JPG, JPEG, WEBP, GIF). Got content-type: {file.content_type}, extension: {file_ext}"
            )

        # Save uploaded file to temporary location
        with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename).suffix) as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_file_path = temp_file.name

        # Extract data from screenshot
        extracted_data, raw_text = extract_from_screenshot(temp_file_path)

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

        # Make screenshot URL unique by adding timestamp
        import time
        unique_source_url = f"screenshot:{file.filename}:{int(time.time() * 1000)}"

        business = db_service.create_business_from_extraction(
            extracted_data=extracted_data,
            raw_html="",  # No HTML for screenshots
            raw_text=raw_text,
            source_url=unique_source_url,
            extraction_status="success" if is_valid else "partial"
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
            status="success" if is_valid else "partial",
            business_id=business.id,
            business=business_response,
            warnings=warnings
        )

    except HTTPException:
        raise
    except ExtractionError as e:
        print(f"[DEBUG] ExtractionError: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        import traceback
        print(f"\n{'='*80}")
        print(f"[ERROR] Exception in extract_business_from_screenshot:")
        print(f"Error type: {type(e).__name__}")
        print(f"Error message: {str(e)}")
        print(f"{'='*80}")
        traceback.print_exc()
        print(f"{'='*80}\n")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")
    finally:
        # Clean up temporary file
        if temp_file_path and os.path.exists(temp_file_path):
            os.unlink(temp_file_path)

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
