"""
Tests for FastAPI endpoints.
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.main import app
from backend.db.database import Base, get_db

# Test database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    """Override database dependency for testing."""
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


@pytest.fixture(scope="function")
def test_db():
    """Create test database for each test."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


class TestHealthEndpoints:
    """Tests for health check endpoints."""

    def test_root_endpoint(self):
        """Test root endpoint returns health status."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"

    def test_health_endpoint(self):
        """Test health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "database" in data


class TestBusinessEndpoints:
    """Tests for business API endpoints."""

    def test_create_manual_business(self, test_db):
        """Test creating a business manually."""
        business_data = {
            "name": "Test Business",
            "industry": "Technology",
            "location": "San Francisco, CA",
            "asking_price": 500000,
            "annual_revenue": 1000000,
            "employees_count": 10
        }

        response = client.post("/api/v1/businesses/manual", json=business_data)
        assert response.status_code == 200

        data = response.json()
        assert data["name"] == "Test Business"
        assert data["industry"] == "Technology"
        assert "id" in data

    def test_list_businesses_empty(self, test_db):
        """Test listing businesses when database is empty."""
        response = client.get("/api/v1/businesses")
        assert response.status_code == 200

        data = response.json()
        assert data["total"] == 0
        assert len(data["businesses"]) == 0

    def test_list_businesses_with_data(self, test_db):
        """Test listing businesses with data."""
        # Create a business first
        business_data = {
            "name": "Test Business",
            "industry": "Technology"
        }
        client.post("/api/v1/businesses/manual", json=business_data)

        # List businesses
        response = client.get("/api/v1/businesses")
        assert response.status_code == 200

        data = response.json()
        assert data["total"] == 1
        assert len(data["businesses"]) == 1
        assert data["businesses"][0]["name"] == "Test Business"

    def test_get_business_by_id(self, test_db):
        """Test getting a specific business by ID."""
        # Create a business
        business_data = {"name": "Test Business", "industry": "Technology"}
        create_response = client.post("/api/v1/businesses/manual", json=business_data)
        business_id = create_response.json()["id"]

        # Get the business
        response = client.get(f"/api/v1/businesses/{business_id}")
        assert response.status_code == 200

        data = response.json()
        assert data["id"] == business_id
        assert data["name"] == "Test Business"

    def test_get_business_not_found(self, test_db):
        """Test getting a non-existent business returns 404."""
        response = client.get("/api/v1/businesses/99999")
        assert response.status_code == 404

    def test_filter_businesses_by_industry(self, test_db):
        """Test filtering businesses by industry."""
        # Create businesses in different industries
        client.post("/api/v1/businesses/manual", json={"name": "Tech Co", "industry": "Technology"})
        client.post("/api/v1/businesses/manual", json={"name": "Coffee Shop", "industry": "Food & Beverage"})

        # Filter by Technology
        response = client.get("/api/v1/businesses", params={"industry": "Technology"})
        assert response.status_code == 200

        data = response.json()
        assert data["total"] == 1
        assert data["businesses"][0]["industry"] == "Technology"

    def test_compare_businesses(self, test_db):
        """Test comparing multiple businesses."""
        # Create two businesses
        resp1 = client.post("/api/v1/businesses/manual", json={
            "name": "Business A",
            "annual_revenue": 500000
        })
        resp2 = client.post("/api/v1/businesses/manual", json={
            "name": "Business B",
            "annual_revenue": 750000
        })

        id1 = resp1.json()["id"]
        id2 = resp2.json()["id"]

        # Compare them
        response = client.get(f"/api/v1/businesses/compare/multiple", params={"ids": f"{id1},{id2}"})
        assert response.status_code == 200

        data = response.json()
        assert len(data) == 2

    def test_get_statistics(self, test_db):
        """Test getting database statistics."""
        # Add some businesses
        client.post("/api/v1/businesses/manual", json={"name": "B1", "asking_price": 100000})
        client.post("/api/v1/businesses/manual", json={"name": "B2", "asking_price": 200000})

        response = client.get("/api/v1/statistics")
        assert response.status_code == 200

        data = response.json()
        assert data["total_businesses"] == 2
        assert "avg_asking_price" in data


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
