"""
Database initialization script.
Run this to create all tables using SQLAlchemy models.
"""
from backend.db.database import engine, Base, SessionLocal
from backend.db.models import Business, FinancialMetric, BusinessDetail, DataSource, TextChunk


def init_database():
    """Create all tables defined in models."""
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("✓ All tables created successfully!")

    # Verify connection
    db = SessionLocal()
    try:
        # Try a simple query
        count = db.query(Business).count()
        print(f"✓ Database connection verified. Current business count: {count}")
    except Exception as e:
        print(f"✗ Database connection failed: {e}")
    finally:
        db.close()


def seed_sample_data():
    """Insert sample data for testing."""
    db = SessionLocal()
    try:
        # Check if sample data already exists
        existing = db.query(Business).filter_by(name="Sample Coffee Shop").first()
        if existing:
            print("Sample data already exists, skipping...")
            return

        # Create sample business
        sample_business = Business(
            name="Sample Coffee Shop",
            description="Established coffee shop in downtown area with loyal customer base",
            industry="Food & Beverage",
            location="Seattle, WA",
            website_url="https://example.com/coffee-shop",
            asking_price=250000,
            source_type="manual",
            is_active=True
        )
        db.add(sample_business)
        db.flush()  # Get the ID without committing

        # Add financial metrics
        financials = FinancialMetric(
            business_id=sample_business.id,
            annual_revenue=500000,
            monthly_revenue=41666.67,
            ebitda=125000,
            net_profit=100000,
            profit_margin=20.0,
            monthly_cash_flow=8333.33,
            annual_cash_flow=100000,
            fiscal_year=2024
        )
        db.add(financials)

        # Add business details
        details = BusinessDetail(
            business_id=sample_business.id,
            employees_count=5,
            years_in_business=8,
            business_model="B2C Retail",
            customer_count=1200,
            owner_hours_per_week=40
        )
        db.add(details)

        # Add data source
        source = DataSource(
            business_id=sample_business.id,
            source_type="manual",
            extraction_status="success"
        )
        db.add(source)

        db.commit()
        print("✓ Sample data inserted successfully!")

    except Exception as e:
        db.rollback()
        print(f"✗ Error inserting sample data: {e}")
    finally:
        db.close()


if __name__ == "__main__":
    print("=" * 50)
    print("Business Acquisition Assistant - Database Setup")
    print("=" * 50)

    init_database()
    seed_sample_data()

    print("\n" + "=" * 50)
    print("Setup complete! You can now start the application.")
    print("=" * 50)
