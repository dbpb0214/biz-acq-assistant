"""
Service layer for database operations.
Handles CRUD operations and complex queries.
"""
from typing import List, Optional, Dict
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, asc
from datetime import datetime

from backend.db.models import Business, FinancialMetric, BusinessDetail, DataSource, TextChunk


class DatabaseService:
    """Service for database operations."""

    def __init__(self, db: Session):
        self.db = db

    def create_business_from_extraction(
        self,
        extracted_data: Dict,
        raw_html: str,
        raw_text: str,
        source_url: str,
        extraction_status: str
    ) -> Business:
        """
        Create a complete business record from extracted data.

        Args:
            extracted_data: Dictionary from LLM extraction
            raw_html: Original HTML content
            raw_text: Cleaned text content
            source_url: URL source
            extraction_status: 'success', 'partial', or 'failed'

        Returns:
            Created Business object
        """
        try:
            # Create business record
            business = Business(
                name=extracted_data.get('name', 'Unknown Business'),
                description=extracted_data.get('description'),
                industry=extracted_data.get('industry'),
                location=extracted_data.get('location'),
                website_url=source_url,
                asking_price=extracted_data.get('asking_price'),
                source_type='url'
            )
            self.db.add(business)
            self.db.flush()  # Get business.id without committing

            # Create financial metrics
            financials = FinancialMetric(
                business_id=business.id,
                annual_revenue=extracted_data.get('annual_revenue'),
                monthly_revenue=extracted_data.get('monthly_revenue'),
                revenue_growth_rate=extracted_data.get('revenue_growth_rate'),
                ebitda=extracted_data.get('ebitda'),
                net_profit=extracted_data.get('net_profit'),
                profit_margin=extracted_data.get('profit_margin'),
                monthly_cash_flow=extracted_data.get('monthly_cash_flow'),
                annual_cash_flow=extracted_data.get('annual_cash_flow'),
                fiscal_year=datetime.now().year
            )
            self.db.add(financials)

            # Create business details
            details = BusinessDetail(
                business_id=business.id,
                employees_count=extracted_data.get('employees_count'),
                years_in_business=extracted_data.get('years_in_business'),
                business_model=extracted_data.get('business_model'),
                customer_count=extracted_data.get('customer_count'),
                owner_hours_per_week=extracted_data.get('owner_hours_per_week')
            )
            self.db.add(details)

            # Create data source record
            source = DataSource(
                business_id=business.id,
                source_type='url',
                source_url=source_url,
                extraction_status=extraction_status,
                raw_html=raw_html,
                raw_text=raw_text
            )
            self.db.add(source)

            # Create text chunks for description (for future RAG)
            if extracted_data.get('description'):
                chunk = TextChunk(
                    business_id=business.id,
                    source_id=None,  # Will be set after source is committed
                    chunk_text=extracted_data['description'],
                    chunk_index=0,
                    chunk_type='description'
                )
                self.db.add(chunk)

            self.db.commit()
            self.db.refresh(business)

            return business

        except Exception as e:
            self.db.rollback()
            raise Exception(f"Failed to save business to database: {str(e)}")

    def create_business_manual(self, data: Dict) -> Business:
        """
        Create a business from manual entry.

        Args:
            data: Dictionary with business data

        Returns:
            Created Business object
        """
        try:
            business = Business(
                name=data['name'],
                description=data.get('description'),
                industry=data.get('industry'),
                location=data.get('location'),
                website_url=data.get('website_url'),
                asking_price=data.get('asking_price'),
                source_type='manual'
            )
            self.db.add(business)
            self.db.flush()

            # Add financial metrics if provided
            if any(k in data for k in ['annual_revenue', 'ebitda', 'net_profit']):
                financials = FinancialMetric(
                    business_id=business.id,
                    annual_revenue=data.get('annual_revenue'),
                    monthly_revenue=data.get('monthly_revenue'),
                    ebitda=data.get('ebitda'),
                    net_profit=data.get('net_profit'),
                    profit_margin=data.get('profit_margin'),
                    fiscal_year=datetime.now().year
                )
                self.db.add(financials)

            # Add business details if provided
            if any(k in data for k in ['employees_count', 'years_in_business']):
                details = BusinessDetail(
                    business_id=business.id,
                    employees_count=data.get('employees_count'),
                    years_in_business=data.get('years_in_business'),
                    business_model=data.get('business_model'),
                    customer_count=data.get('customer_count')
                )
                self.db.add(details)

            self.db.commit()
            self.db.refresh(business)

            return business

        except Exception as e:
            self.db.rollback()
            raise Exception(f"Failed to create manual business entry: {str(e)}")

    def get_business(self, business_id: int) -> Optional[Business]:
        """Get a single business by ID."""
        return self.db.query(Business).filter(Business.id == business_id).first()

    def list_businesses(
        self,
        industry: Optional[str] = None,
        min_revenue: Optional[float] = None,
        max_price: Optional[float] = None,
        sort_by: str = 'created_at',
        ascending: bool = False,
        limit: int = 100
    ) -> List[Business]:
        """
        List businesses with optional filters.

        Args:
            industry: Filter by industry
            min_revenue: Minimum annual revenue
            max_price: Maximum asking price
            sort_by: Field to sort by
            ascending: Sort direction
            limit: Maximum results to return

        Returns:
            List of Business objects
        """
        query = self.db.query(Business).filter(Business.is_active == True)

        # Apply filters
        if industry:
            query = query.filter(Business.industry == industry)

        if max_price:
            query = query.filter(Business.asking_price <= max_price)

        if min_revenue:
            query = query.join(FinancialMetric).filter(
                FinancialMetric.annual_revenue >= min_revenue
            )

        # Apply sorting
        sort_field = getattr(Business, sort_by, Business.created_at)
        if ascending:
            query = query.order_by(asc(sort_field))
        else:
            query = query.order_by(desc(sort_field))

        return query.limit(limit).all()

    def compare_businesses(self, business_ids: List[int]) -> List[Dict]:
        """
        Get comparison data for multiple businesses.

        Args:
            business_ids: List of business IDs to compare

        Returns:
            List of dictionaries with business comparison data
        """
        businesses = self.db.query(Business).filter(Business.id.in_(business_ids)).all()

        comparison_data = []
        for business in businesses:
            financial = business.financial_metrics[0] if business.financial_metrics else None
            details = business.business_details

            comparison_data.append({
                'id': business.id,
                'name': business.name,
                'industry': business.industry,
                'asking_price': float(business.asking_price) if business.asking_price else None,
                'annual_revenue': float(financial.annual_revenue) if financial and financial.annual_revenue else None,
                'profit_margin': float(financial.profit_margin) if financial and financial.profit_margin else None,
                'ebitda': float(financial.ebitda) if financial and financial.ebitda else None,
                'employees': details.employees_count if details else None,
                'years_in_business': details.years_in_business if details else None
            })

        return comparison_data

    def get_business_statistics(self) -> Dict:
        """Get overall statistics about businesses in the database."""
        total = self.db.query(Business).filter(Business.is_active == True).count()

        # Get average metrics
        avg_price = self.db.query(Business.asking_price).filter(
            Business.asking_price != None
        ).all()

        avg_revenue = self.db.query(FinancialMetric.annual_revenue).filter(
            FinancialMetric.annual_revenue != None
        ).all()

        return {
            'total_businesses': total,
            'avg_asking_price': sum(p[0] for p in avg_price) / len(avg_price) if avg_price else 0,
            'avg_annual_revenue': sum(r[0] for r in avg_revenue) / len(avg_revenue) if avg_revenue else 0
        }
