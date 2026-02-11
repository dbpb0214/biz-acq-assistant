-- Initialize database for Business Acquisition Assistant
-- This file is automatically run by Docker when creating the container

\c bizacq_db;

-- Run the schema
\i /docker-entrypoint-initdb.d/../schema.sql

-- Insert sample data for testing
INSERT INTO businesses (name, description, industry, location, website_url, asking_price, source_type)
VALUES
    ('Sample Coffee Shop', 'Established coffee shop in downtown area with loyal customer base', 'Food & Beverage', 'Seattle, WA', 'https://example.com/coffee', 250000, 'manual');

INSERT INTO financial_metrics (business_id, annual_revenue, monthly_revenue, ebitda, net_profit, profit_margin, fiscal_year)
VALUES
    (1, 500000, 41666.67, 125000, 100000, 20.0, 2024);

INSERT INTO business_details (business_id, employees_count, years_in_business, business_model, customer_count, owner_hours_per_week)
VALUES
    (1, 5, 8, 'B2C Retail', 1200, 40);
