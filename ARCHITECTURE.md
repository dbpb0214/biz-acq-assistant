# Architecture Documentation

## Database Schema

### Core Tables

#### `businesses`
Primary table storing core business information.

| Column | Type | Description |
|--------|------|-------------|
| id | SERIAL | Primary key |
| name | VARCHAR(255) | Business name |
| description | TEXT | Business description |
| industry | VARCHAR(100) | Industry category |
| location | VARCHAR(255) | Geographic location |
| website_url | VARCHAR(500) | Source URL (unique) |
| asking_price | NUMERIC(15,2) | Listed sale price |
| source_type | VARCHAR(50) | How data was acquired |
| is_active | BOOLEAN | Active listing flag |
| created_at | TIMESTAMP | Record creation time |
| updated_at | TIMESTAMP | Last update time |

#### `financial_metrics`
Financial data for each business, can have multiple periods.

| Column | Type | Description |
|--------|------|-------------|
| id | SERIAL | Primary key |
| business_id | INTEGER | FK to businesses |
| annual_revenue | NUMERIC(15,2) | Yearly revenue |
| monthly_revenue | NUMERIC(15,2) | Monthly revenue |
| ebitda | NUMERIC(15,2) | Earnings before interest, taxes, depreciation, amortization |
| net_profit | NUMERIC(15,2) | Bottom line profit |
| profit_margin | NUMERIC(5,2) | Profit margin % |
| monthly_cash_flow | NUMERIC(15,2) | Monthly cash flow |
| fiscal_year | INTEGER | Year for this data |

#### `business_details`
Additional operational details (1:1 with businesses).

| Column | Type | Description |
|--------|------|-------------|
| business_id | INTEGER | FK to businesses |
| employees_count | INTEGER | Number of employees |
| years_in_business | INTEGER | Time in operation |
| customer_count | INTEGER | Total customers |
| owner_hours_per_week | NUMERIC(5,2) | Time commitment |

#### `data_sources`
Tracks where data came from for each business.

| Column | Type | Description |
|--------|------|-------------|
| business_id | INTEGER | FK to businesses |
| source_type | VARCHAR(50) | url/manual/screenshot/document |
| source_url | VARCHAR(500) | Original URL if applicable |
| extraction_status | VARCHAR(50) | success/partial/failed |
| raw_html | TEXT | Original HTML content |
| raw_text | TEXT | Cleaned text content |

## Data Flow

### URL Extraction Flow

```
User submits URL
    ↓
FastAPI endpoint receives request
    ↓
Extraction Service:
  1. Fetch HTML (requests)
  2. Parse & clean (BeautifulSoup)
  3. Extract text content
  4. Send to OpenAI GPT-4
  5. Parse JSON response
    ↓
Database Service:
  1. Create business record
  2. Create financial_metrics record
  3. Create business_details record
  4. Create data_sources record
  5. Create text_chunks for RAG (Phase 2)
    ↓
Return success response
```

### Query Flow (Phase 1)

```
User asks: "Which business has best margins?"
    ↓
SQL query:
  SELECT b.name, fm.profit_margin
  FROM businesses b
  JOIN financial_metrics fm ON b.id = fm.business_id
  ORDER BY fm.profit_margin DESC
  LIMIT 5
    ↓
Format results
    ↓
Return to UI
```

## LLM Prompt Strategy

### Extraction Prompt Template

```
You are a business data extraction assistant. Extract structured information from the provided business listing.

INPUT TEXT:
{raw_text}

Extract the following information and return ONLY valid JSON:

{
  "name": "Business name",
  "description": "Brief description",
  "industry": "Industry category",
  "location": "City, State",
  "asking_price": 123456.78,
  "annual_revenue": 500000.00,
  "monthly_revenue": 41666.67,
  "ebitda": 125000.00,
  "net_profit": 100000.00,
  "profit_margin": 20.0,
  "employees_count": 5,
  "years_in_business": 8,
  "customer_count": 1200
}

Rules:
- Use null for missing values
- Numbers should be numeric, not strings
- Percentages as decimals (20% = 20.0)
- If you cannot extract a value with confidence, use null
```

### Error Handling Strategy

1. **URL Fetch Failures**: Return clear error message, log attempt, don't create DB record
2. **LLM JSON Parse Errors**: Retry once with stricter prompt, fall back to manual entry
3. **Partial Extractions**: Save what we have, mark extraction_status as 'partial'
4. **Database Errors**: Rollback transaction, return error to user

## API Endpoints (Phase 1)

### POST /businesses/extract
Extract business data from URL.

Request:
```json
{
  "url": "https://example.com/business-listing"
}
```

Response:
```json
{
  "id": 1,
  "status": "success",
  "business": {
    "id": 1,
    "name": "ABC Coffee Shop",
    "asking_price": 250000,
    ...
  }
}
```

### POST /businesses/manual
Manually add business data.

Request:
```json
{
  "name": "XYZ Restaurant",
  "description": "...",
  "annual_revenue": 500000,
  ...
}
```

### GET /businesses
List all businesses with optional filters.

Query params:
- `industry`: Filter by industry
- `min_revenue`: Minimum revenue
- `max_price`: Maximum asking price
- `sort_by`: Field to sort by

### GET /businesses/{id}
Get detailed business information.

### GET /businesses/compare
Compare multiple businesses.

Query params:
- `ids`: Comma-separated business IDs

## Testing Strategy

### Unit Tests
- `test_extraction_service.py`: Test HTML parsing, LLM interaction
- `test_database.py`: Test CRUD operations
- `test_api.py`: Test endpoint responses

### Integration Tests
- Test full URL → extraction → storage flow
- Test query endpoints with sample data

### Validation Tests
- Verify LLM returns valid JSON
- Check database constraints work
- Test error handling paths

### What to Test

1. **Extraction Quality**: Compare LLM output to expected values for known URLs
2. **Error Handling**: Simulate failures (bad URLs, malformed HTML, LLM errors)
3. **Data Integrity**: Verify foreign keys, constraints work
4. **API Contracts**: Ensure responses match schema

## Phase 2 Preview: RAG Integration

Will add:
- `embeddings` column to `text_chunks` (vector type with pgvector)
- Vector similarity search
- Hybrid query router (SQL + vector search)
- Citation system linking answers to chunks
