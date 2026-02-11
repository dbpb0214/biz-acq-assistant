# Quick Start - Get Running in 5 Minutes

The fastest way to get your Business Acquisition Assistant running.

## TL;DR

```bash
# 1. Setup environment
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# 2. Install and setup
make setup

# 3. Start services (in separate terminals)
make run-api   # Terminal 1
make run-ui    # Terminal 2

# 4. Open browser to http://localhost:8501
```

## Prerequisites

- Python 3.11+
- Docker Desktop (running)
- Ollama or OpenAI API key 

## Step-by-Step

### 1. Configure API Key (2 minutes)

```bash
# Copy environment template
cp .env.example .env

# Edit .env and replace with your actual key
# OPENAI_API_KEY=sk-your-key-here
```

Get an API key at [platform.openai.com](https://platform.openai.com/api-keys)

### 2. Setup Everything (2 minutes)

```bash
# This installs dependencies, starts database, creates tables
make setup
```

You should see:
```
✓ All tables created successfully!
✓ Database connection verified. Current business count: 1
✓ Sample data inserted successfully!
```

### 3. Start Services (1 minute)

**Terminal 1 - API:**
```bash
source venv/bin/activate
make run-api
```

**Terminal 2 - UI:**
```bash
source venv/bin/activate
make run-ui
```

The UI will automatically open at [http://localhost:8501](http://localhost:8501)

## Verify It Works

1. **Dashboard**: See the sample Coffee Shop business
2. **Add Business**: Try manual entry
3. **Browse**: View all businesses
4. **Compare**: Select 2+ businesses to compare

## Optional: Test URL Extraction

1. Go to "Add Business" → "Extract from URL"
2. Try a URL from:
   - BizBuySell.com
   - Flippa.com
   - Any business listing site
3. Wait 10-20 seconds
4. See extracted data

**Note:** This uses ~$0.01-0.05 of API credits per extraction

## Troubleshooting

### "Database connection failed"
```bash
docker ps | grep postgres  # Should see container running
docker-compose up -d       # If not running
```

### "Module not found"
```bash
source venv/bin/activate   # Make sure venv is active
pip install -r requirements.txt
```

### "Port already in use"
```bash
lsof -ti:8000 | xargs kill -9  # Kill process on port 8000
```

## Useful Commands

```bash
make help         # Show all available commands
make test         # Run test suite
make db-reset     # Reset database (destroys data!)
make db-shell     # Open PostgreSQL shell
make stop         # Stop all services
make clean        # Clean up temporary files
```

## Next Steps

- Read [SETUP_GUIDE.md](SETUP_GUIDE.md) for detailed setup
- Read [PHASE_1_IMPLEMENTATION.md](PHASE_1_IMPLEMENTATION.md) for technical details
- Read [ARCHITECTURE.md](ARCHITECTURE.md) for database schema
- Check out the code in `backend/` and `frontend/`

## API Documentation

Once running, visit:
- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

## File Structure

```
biz-acq-assistant-ai/
├── backend/              # FastAPI backend
│   ├── api/             # REST endpoints
│   ├── db/              # Database models
│   ├── services/        # Business logic
│   └── prompts/         # LLM templates
├── frontend/            # Streamlit UI
├── tests/               # Test suite
└── docker-compose.yml   # PostgreSQL
```

## Cost Estimate

- Phase 1 development: ~$5-10
- 100 URL extractions: ~$2-5
- Daily testing: ~$1-2

## Getting Help

If stuck, check:
1. Error messages in terminal
2. [SETUP_GUIDE.md](SETUP_GUIDE.md) troubleshooting section
3. Database logs: `docker-compose logs postgres`
4. API health: `curl http://localhost:8000/health`

Happy building! 🚀
