# Phase 1 Implementation Guide

Detailed technical guide answering your specific questions about implementing Phase 1.

## Your Specific Questions Answered

### 1. Best way to structure the extraction prompt for consistent JSON output?

**Answer:** Use OpenAI's `response_format={"type": "json_object"}` parameter combined with:

1. **Clear system prompt** defining role and rules
2. **Structured template** with exact JSON schema
3. **Low temperature** (0.1) for consistency
4. **Explicit null handling** rules

See the implementation in [backend/prompts/extraction_prompt.py](backend/prompts/extraction_prompt.py):

```python
# System prompt establishes rules
EXTRACTION_SYSTEM_PROMPT = """You are a business data extraction assistant...
Rules:
1. Return ONLY valid JSON
2. Use null for missing values - never guess
3. Extract only explicitly stated information
..."""

# User prompt provides exact schema
EXTRACTION_USER_PROMPT_TEMPLATE = """
Extract business information from: {text}

Return JSON with these fields:
{
  "name": "string or null",
  "asking_price": 123456.78 (number or null),
  ...
}
"""

# API call with JSON mode
response = client.chat.completions.create(
    model="gpt-4-turbo-preview",
    temperature=0.1,  # Low temp for consistency
    response_format={"type": "json_object"}  # Force JSON
)
```

**Key learnings:**
- `response_format={"type": "json_object"}` ensures valid JSON
- Explicit "use null" instructions prevent hallucination
- Examples in prompt help but aren't required
- Temperature 0.1 balances consistency and creativity

### 2. How to handle extraction failures gracefully?

**Answer:** Multi-layer error handling with graceful degradation:

See [backend/services/extraction_service.py](backend/services/extraction_service.py):

```python
def extract_from_url(url: str):
    try:
        # Layer 1: URL fetch failures
        raw_html, cleaned_text = fetch_url_content(url)
    except ExtractionError as e:
        # Return error, don't create DB record
        raise HTTPException(400, detail=str(e))

    try:
        # Layer 2: LLM extraction failures
        extracted_data = extract_with_llm(cleaned_text)
    except ExtractionError:
        # Retry once with stricter prompt, then fail
        extracted_data = extract_with_llm(cleaned_text, retry=True)

    # Layer 3: Validation
    is_valid, warnings = validate_extraction(extracted_data)

    if not is_valid:
        # Save as 'failed' status for manual review
        status = 'failed'
    elif warnings:
        # Save as 'partial' with warnings
        status = 'partial'
    else:
        status = 'success'

    # Always save raw data for debugging
    save_with_status(extracted_data, raw_html, status)
```

**Failure modes handled:**
1. **URL doesn't load**: Return 400 error immediately
2. **LLM returns bad JSON**: Retry once, then fail gracefully
3. **Partial extraction**: Save with 'partial' status and warnings
4. **Database errors**: Rollback transaction, preserve raw data

### 3. Should you use SQLAlchemy or raw SQL?

**Answer:** Use SQLAlchemy for Phase 1. Here's why:

**Pros of SQLAlchemy:**
- Type safety with Pydantic models
- Automatic relationship handling
- Migration support for later phases
- Better for FastAPI integration
- Easier testing with in-memory SQLite

**When to use raw SQL:**
- Phase 2 complex aggregations
- Performance-critical queries
- Vector similarity searches (Phase 2)

**Our implementation:**
- SQLAlchemy for CRUD: [backend/db/models.py](backend/db/models.py)
- SQLAlchemy for relationships and joins
- Raw SQL ready for complex analytics (Phase 3)

Example from [backend/services/database_service.py](backend/services/database_service.py):

```python
# SQLAlchemy makes this clean and type-safe
def list_businesses(self, min_revenue=None):
    query = self.db.query(Business)

    if min_revenue:
        query = query.join(FinancialMetric).filter(
            FinancialMetric.annual_revenue >= min_revenue
        )

    return query.all()
```

### 4. Right chunking strategy for business descriptions?

**Answer:** For Phase 1, simple chunking. For Phase 2, semantic chunking:

**Phase 1 (current implementation):**
- Store full description as single chunk
- Store in `text_chunks` table for future use
- No overlap needed yet

**Phase 2 (RAG implementation):**
- Chunk size: 500-1000 characters
- Overlap: 100-200 characters
- Chunk by semantic boundaries (paragraphs, sections)
- Use LangChain's RecursiveCharacterTextSplitter

**Chunking strategy:**

```python
# Phase 2 preview
from langchain.text_splitter import RecursiveCharacterTextSplitter

splitter = RecursiveCharacterTextSplitter(
    chunk_size=800,
    chunk_overlap=150,
    separators=["\n\n", "\n", ". ", " ", ""]
)

chunks = splitter.split_text(business_description)
```

**Why this strategy:**
- 800 chars ≈ 200 tokens = good embedding size
- 150 char overlap prevents context loss at boundaries
- Semantic separators preserve meaning
- Works well with OpenAI embeddings

### 5. How to validate LLM citations reference retrieved chunks?

**Answer:** Citation validation system (Phase 2):

**Phase 1:** Not implemented yet (no citations in Phase 1)

**Phase 2 approach:**

```python
def validate_citation(answer: str, chunks: list) -> bool:
    """Validate that citations match retrieved chunks."""

    # Extract citation markers from answer
    # Format: "According to the listing [1]..."
    cited_indices = extract_citation_numbers(answer)

    # Verify each citation
    for idx in cited_indices:
        if idx >= len(chunks):
            return False  # Invalid citation

        # Check that cited text appears in chunk
        chunk_text = chunks[idx]['text']
        cited_snippet = extract_cited_text(answer, idx)

        if cited_snippet not in chunk_text:
            return False  # Hallucinated citation

    return True
```

**Implementation plan:**
1. Prompt LLM to include [1], [2] markers
2. Return chunks with indices
3. Validate citations reference correct chunks
4. Penalize hallucinated citations in prompt

---

## Implementation Details

### Project Structure Explained

```
biz-acq-assistant-ai/
├── backend/
│   ├── db/                 # Database layer
│   │   ├── models.py      # SQLAlchemy models
│   │   ├── database.py    # Connection & session
│   │   └── schema.sql     # Raw SQL schema
│   │
│   ├── services/          # Business logic
│   │   ├── extraction_service.py  # URL → LLM extraction
│   │   └── database_service.py    # CRUD operations
│   │
│   ├── prompts/           # LLM prompts
│   │   └── extraction_prompt.py   # Extraction templates
│   │
│   ├── api/               # FastAPI routes
│   │   ├── routes.py      # Endpoint definitions
│   │   └── schemas.py     # Pydantic request/response models
│   │
│   └── main.py            # FastAPI app entry point
│
├── frontend/
│   └── streamlit_app.py   # Streamlit UI
│
├── tests/                 # Test suite
│   ├── test_extraction_service.py
│   ├── test_api.py
│   └── test_database.py
│
├── docker-compose.yml     # PostgreSQL container
├── requirements.txt       # Python dependencies
└── .env.example          # Environment template
```

### Key Architecture Patterns

**1. Service Layer Pattern**
- Services contain business logic
- Controllers (routes) just orchestrate
- Easier to test and reuse

**2. Dependency Injection**
- Database sessions injected via FastAPI's `Depends()`
- Makes testing easy (swap real DB for test DB)

**3. Request/Response Models**
- Pydantic schemas validate all inputs/outputs
- Auto-generated API docs
- Type safety throughout

**4. Error Handling**
- Custom exceptions (`ExtractionError`)
- Graceful degradation (partial extraction)
- All errors logged with context

### Database Schema Deep Dive

**Normalization strategy:**
- 1:N for `businesses` → `financial_metrics` (multiple periods)
- 1:1 for `businesses` → `business_details` (single record)
- Separate `data_sources` table tracks extraction metadata

**Why this design:**
- Supports historical financial data (multiple years)
- Keeps core business table clean
- Raw data preserved for debugging/retraining
- Ready for multi-source data (Phase 3)

**Indexes:**
- Added on common filter fields (industry, created_at)
- Foreign keys automatically indexed
- Trade-off: Write speed vs. read speed (optimizing for reads)

### API Design Philosophy

**RESTful conventions:**
- `POST /businesses/extract` - Create via extraction
- `POST /businesses/manual` - Create manually
- `GET /businesses` - List with filters
- `GET /businesses/{id}` - Get single
- `GET /businesses/compare/multiple` - Special query

**Why this design:**
- Clear resource-oriented URLs
- Follows REST best practices
- Easy to understand and extend
- Works well with frontend frameworks

### Testing Strategy

**Unit tests:**
- Mock external dependencies (OpenAI, HTTP requests)
- Fast execution
- Test edge cases

**Integration tests:**
- Use test database (SQLite in-memory)
- Test full request → response flow
- Verify database state

**What we don't test:**
- Third-party libraries (requests, OpenAI SDK)
- Database internals (SQLAlchemy, PostgreSQL)

**Test coverage goals:**
- Core business logic: 90%+
- API endpoints: 100%
- Utils and helpers: 80%+

### Performance Considerations

**Current bottlenecks:**
1. LLM API calls (10-20s per extraction)
2. HTML parsing for large pages
3. Database queries not optimized yet

**Phase 1 optimizations:**
- Connection pooling (SQLAlchemy)
- HTML text truncation (4000 words max)
- Low temperature for faster LLM responses

**Future optimizations (Phase 2+):**
- Async extraction (FastAPI background tasks)
- Redis caching for common queries
- Batch processing for multiple URLs
- Vector index for semantic search

### Security Considerations

**Current implementation:**
- Environment variables for secrets
- Input validation via Pydantic
- SQL injection prevention (SQLAlchemy)
- CORS configured (restrict in production)

**Production requirements:**
- Rate limiting on API endpoints
- Authentication/authorization
- HTTPS only
- Input sanitization for XSS
- Database backups

---

## Development Workflow

### Daily Development Loop

1. **Start services**
   ```bash
   docker-compose up -d
   uvicorn backend.main:app --reload
   streamlit run frontend/streamlit_app.py
   ```

2. **Make changes** to code

3. **Test manually** in Streamlit UI

4. **Write tests** for new features
   ```bash
   pytest tests/test_yourfeature.py -v
   ```

5. **Commit changes**
   ```bash
   git add .
   git commit -m "Add feature X"
   ```

### Debugging Tips

**API issues:**
- Check FastAPI logs in terminal
- Use `/docs` to test endpoints directly
- Add print statements in services

**Database issues:**
- Connect with `docker exec -it bizacq_postgres psql -U bizacq_user -d bizacq_db`
- Use `\d tablename` to inspect schema
- Check foreign key constraints

**Extraction issues:**
- Log raw HTML to file
- Test prompt in OpenAI Playground first
- Check token usage (4000 word limit)

**Streamlit issues:**
- Check browser console for errors
- Streamlit auto-reloads on file changes
- Use `st.write()` for debugging

---

## Phase 2 Preview

Once Phase 1 is stable, Phase 2 adds:

### Document Upload
- PDF parsing (PyPDF2)
- Excel reading (pandas)
- Chunk and embed documents
- Store in vector DB

### Vector Database Integration
- Add pgvector extension to PostgreSQL
  OR
- Use Pinecone/Qdrant cloud service
- Embed text chunks
- Semantic search

### RAG System
- Query router (SQL vs. vector)
- Hybrid retrieval
- LLM answer generation with citations
- Citation validation

### Implementation estimate
- 1-2 weeks with current architecture
- Most code already structured for RAG

---

## Cost Management

### OpenAI API Costs

**Phase 1 usage:**
- Extraction: ~1000 tokens input, 500 tokens output
- Cost per extraction: ~$0.01-0.05
- Development (100 tests): ~$2-5

**Phase 2 usage:**
- Embeddings: $0.0001 per 1K tokens
- RAG queries: ~$0.02 per question
- Development (500 tests): ~$20-30

**Total Phase 1+2 budget: $50-100** ✓

### Optimization tips
- Use `gpt-3.5-turbo` for testing prompts
- Cache common extractions
- Batch embed chunks
- Monitor usage at platform.openai.com/usage

---

## Common Pitfalls

### 1. LLM Hallucination
**Problem:** LLM makes up numbers
**Solution:** Strict prompt rules, validation, low temperature

### 2. Inconsistent Extraction
**Problem:** Same URL gives different results
**Solution:** Temperature 0.1, specific examples, JSON mode

### 3. Database Integrity
**Problem:** Orphaned records, missing relationships
**Solution:** Foreign keys, cascade deletes, transactions

### 4. Error Handling
**Problem:** Silent failures, lost data
**Solution:** Try-except blocks, status fields, logging

### 5. API Rate Limits
**Problem:** Too many OpenAI calls
**Solution:** Retry with backoff, queue system (Phase 2)

---

## Success Metrics

**Phase 1 MVP is successful when:**

1. ✅ Can extract ≥70% of fields from typical listings
2. ✅ No crashes on invalid URLs
3. ✅ Manual entry works 100% of time
4. ✅ Comparison shows correct data
5. ✅ All tests pass
6. ✅ Under $10 API costs for development

**Ready for Phase 2 when:**
- 10+ businesses in database
- Extraction prompt refined
- Edge cases documented
- Performance acceptable (<30s per extraction)

---

## Next Steps After Phase 1

1. **Refine extraction**
   - Test with 20+ real URLs
   - Document failure cases
   - Improve prompt iteratively

2. **Add features**
   - Export to CSV
   - Email notifications
   - Deal pipeline (Kanban board)

3. **Prepare Phase 2**
   - Research vector databases
   - Test document parsing
   - Design RAG architecture

4. **Portfolio prep**
   - Deploy to cloud (Render, Railway)
   - Add screenshots to README
   - Write blog post about learnings

**You're ready to build! Start with SETUP_GUIDE.md to get running.**
