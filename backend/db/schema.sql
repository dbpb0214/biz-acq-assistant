-- Business Acquisition Assistant Database Schema
-- Phase 1: Core tables for business data storage

-- Businesses table: Core business information
CREATE TABLE IF NOT EXISTS businesses (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    industry VARCHAR(100),
    location VARCHAR(255),
    website_url VARCHAR(500),
    asking_price NUMERIC(15, 2),

    -- Timestamps
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- Metadata
    source_type VARCHAR(50), -- 'url', 'manual', 'screenshot', 'document'
    is_active BOOLEAN DEFAULT true,

    CONSTRAINT unique_website UNIQUE(website_url)
);

-- Financial metrics table: Key financial data
CREATE TABLE IF NOT EXISTS financial_metrics (
    id SERIAL PRIMARY KEY,
    business_id INTEGER NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,

    -- Revenue metrics
    annual_revenue NUMERIC(15, 2),
    monthly_revenue NUMERIC(15, 2),
    revenue_growth_rate NUMERIC(5, 2), -- Percentage

    -- Profitability metrics
    ebitda NUMERIC(15, 2),
    net_profit NUMERIC(15, 2),
    profit_margin NUMERIC(5, 2), -- Percentage

    -- Cash flow metrics
    monthly_cash_flow NUMERIC(15, 2),
    annual_cash_flow NUMERIC(15, 2),

    -- Valuation metrics
    multiple NUMERIC(5, 2), -- Revenue or EBITDA multiple

    -- Time period this data represents
    fiscal_year INTEGER,
    period_start DATE,
    period_end DATE,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT unique_business_period UNIQUE(business_id, fiscal_year)
);

-- Business details table: Additional structured information
CREATE TABLE IF NOT EXISTS business_details (
    id SERIAL PRIMARY KEY,
    business_id INTEGER NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,

    -- Operational details
    employees_count INTEGER,
    years_in_business INTEGER,
    business_model VARCHAR(100),

    -- Assets
    inventory_value NUMERIC(15, 2),
    equipment_value NUMERIC(15, 2),
    real_estate_included BOOLEAN DEFAULT false,

    -- Customer metrics
    customer_count INTEGER,
    recurring_revenue_percentage NUMERIC(5, 2),

    -- Time commitment
    owner_hours_per_week NUMERIC(5, 2),

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT unique_business_details UNIQUE(business_id)
);

-- Data sources table: Track where information came from
CREATE TABLE IF NOT EXISTS data_sources (
    id SERIAL PRIMARY KEY,
    business_id INTEGER NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,

    source_type VARCHAR(50) NOT NULL, -- 'url', 'manual', 'screenshot', 'document'
    source_url VARCHAR(500),
    source_file_path VARCHAR(500),

    -- Extraction metadata
    extracted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    extraction_status VARCHAR(50), -- 'success', 'partial', 'failed'
    extraction_errors TEXT,

    -- Raw data storage
    raw_html TEXT,
    raw_text TEXT,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Extracted text chunks table: For RAG (Phase 2)
-- Keeping this minimal for now, will expand in Phase 2
CREATE TABLE IF NOT EXISTS text_chunks (
    id SERIAL PRIMARY KEY,
    business_id INTEGER NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,
    source_id INTEGER REFERENCES data_sources(id) ON DELETE CASCADE,

    chunk_text TEXT NOT NULL,
    chunk_index INTEGER,
    chunk_type VARCHAR(50), -- 'description', 'financials', 'risks', etc.

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT unique_chunk UNIQUE(business_id, source_id, chunk_index)
);

-- Indexes for common queries
CREATE INDEX IF NOT EXISTS idx_businesses_industry ON businesses(industry);
CREATE INDEX IF NOT EXISTS idx_businesses_is_active ON businesses(is_active);
CREATE INDEX IF NOT EXISTS idx_businesses_created_at ON businesses(created_at);

CREATE INDEX IF NOT EXISTS idx_financials_business_id ON financial_metrics(business_id);
CREATE INDEX IF NOT EXISTS idx_financials_fiscal_year ON financial_metrics(fiscal_year);

CREATE INDEX IF NOT EXISTS idx_details_business_id ON business_details(business_id);

CREATE INDEX IF NOT EXISTS idx_sources_business_id ON data_sources(business_id);
CREATE INDEX IF NOT EXISTS idx_sources_type ON data_sources(source_type);

CREATE INDEX IF NOT EXISTS idx_chunks_business_id ON text_chunks(business_id);

-- Trigger to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_businesses_updated_at BEFORE UPDATE ON businesses
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_financials_updated_at BEFORE UPDATE ON financial_metrics
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_details_updated_at BEFORE UPDATE ON business_details
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
