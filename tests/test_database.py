"""
Tests for database models and operations.
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.db.database import Base
from backend.db.models import Business, FinancialMetric, BusinessDetail, DataSource
from backend.services.database_service import DatabaseService

# Test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db_session():
    """Create a fresh database for each test."""
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    yield session
    session.close()
    Base.metadata.drop_all(bind=engine)


class TestBusinessModel:
    """Tests for Business model."""

    def test_create_business(self, db_session):
        """Test creating a basic business record."""
        business = Business(
            name="Test Business",
            industry="Technology",
            location="San Francisco, CA",
            asking_price=500000
        )
        db_session.add(business)
        db_session.commit()

        assert business.id is not None
        assert business.name == "Test Business"
        assert business.is_active is True

    def test_business_relationships(self, db_session):
        """Test business relationships with related tables."""
        business = Business(name="Test Business")
        db_session.add(business)
        db_session.flush()

        # Add financial metrics
        financials = FinancialMetric(
            business_id=business.id,
            annual_revenue=500000,
            profit_margin=20.0
        )
        db_session.add(financials)

        # Add business details
        details = BusinessDetail(
            business_id=business.id,
            employees_count=10
        )
        db_session.add(details)

        db_session.commit()

        # Test relationships
        assert len(business.financial_metrics) == 1
        assert business.business_details.employees_count == 10


class TestDatabaseService:
    """Tests for DatabaseService."""

    def test_create_business_from_extraction(self, db_session):
        """Test creating business from extracted data."""
        extracted_data = {
            "name": "Coffee Shop",
            "industry": "Food & Beverage",
            "asking_price": 250000,
            "annual_revenue": 500000,
            "employees_count": 5
        }

        service = DatabaseService(db_session)
        business = service.create_business_from_extraction(
            extracted_data=extracted_data,
            raw_html="<html>test</html>",
            raw_text="test text",
            source_url="https://example.com",
            extraction_status="success"
        )

        assert business.id is not None
        assert business.name == "Coffee Shop"
        assert len(business.financial_metrics) > 0
        assert business.business_details.employees_count == 5

    def test_list_businesses_with_filters(self, db_session):
        """Test listing businesses with filters."""
        service = DatabaseService(db_session)

        # Create test businesses
        service.create_business_manual({
            "name": "Tech Startup",
            "industry": "Technology",
            "annual_revenue": 1000000
        })
        service.create_business_manual({
            "name": "Coffee Shop",
            "industry": "Food & Beverage",
            "annual_revenue": 300000
        })

        # Filter by industry
        tech_businesses = service.list_businesses(industry="Technology")
        assert len(tech_businesses) == 1
        assert tech_businesses[0].name == "Tech Startup"

        # Filter by revenue
        high_revenue = service.list_businesses(min_revenue=500000)
        assert len(high_revenue) == 1

    def test_compare_businesses(self, db_session):
        """Test business comparison."""
        service = DatabaseService(db_session)

        # Create businesses
        b1 = service.create_business_manual({
            "name": "Business A",
            "annual_revenue": 500000
        })
        b2 = service.create_business_manual({
            "name": "Business B",
            "annual_revenue": 750000
        })

        # Compare
        comparison = service.compare_businesses([b1.id, b2.id])

        assert len(comparison) == 2
        assert comparison[0]["name"] == "Business A"
        assert comparison[1]["annual_revenue"] == 750000


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
