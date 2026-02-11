# Setup Guide - Phase 1 MVP

Complete step-by-step guide to get your Business Acquisition Assistant running locally.

## Prerequisites

Before you begin, ensure you have:

1. **Python 3.11+** installed
   ```bash
   python --version  # Should be 3.11 or higher
   ```

2. **Docker Desktop** installed and running
   - Download from [docker.com](https://www.docker.com/products/docker-desktop)
   - Verify: `docker --version`

3. **OpenAI API Key**
   - Sign up at [platform.openai.com](https://platform.openai.com)
   - Create an API key in the API Keys section
   - You'll need ~$5-10 in credits for development

## Step 1: Clone and Setup Project

```bash
# Navigate to your projects directory
cd ~/Code

# If not already cloned, you're already in the project directory
cd biz-acq-assistant-ai

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
# venv\Scripts\activate

# Verify activation (you should see (venv) in your prompt)
which python  # Should point to venv/bin/python
```

## Step 2: Install Dependencies

```bash
# Upgrade pip
pip install --upgrade pip

# Install all required packages
pip install -r requirements.txt

# Verify installation
pip list | grep fastapi  # Should show fastapi
pip list | grep openai   # Should show openai
```

## Step 3: Configure Environment Variables

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env file with your settings
# You can use any text editor:
nano .env
# OR
code .env  # If using VS Code
```

**Required changes in .env:**

```bash
# Update this with your actual OpenAI API key
OPENAI_API_KEY=sk-your-actual-api-key-here

# Database URL (default is fine for local development)
DATABASE_URL=postgresql://bizacq_user:your_password@localhost:5432/bizacq_db

# You can change the password if you want (make sure to update docker-compose.yml too)
```

## Step 4: Start PostgreSQL Database

```bash
# Start PostgreSQL in Docker (runs in background)
docker-compose up -d

# Verify it's running
docker ps  # Should show bizacq_postgres container

# Check logs if needed
docker-compose logs postgres
```

**Wait 10 seconds** for PostgreSQL to fully initialize.

## Step 5: Initialize Database

```bash
# Run the initialization script
cd backend/db
python init_db.py

# You should see:
# Creating database tables...
# ✓ All tables created successfully!
# ✓ Database connection verified. Current business count: 1
# ✓ Sample data inserted successfully!

# Return to project root
cd ../..
```

## Step 6: Start the Backend API

```bash
# Open a new terminal window/tab
# Activate venv again
source venv/bin/activate

# Start FastAPI server
uvicorn backend.main:app --reload --port 8000

# You should see:
# INFO: Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

**Test the API:**
- Open browser to [http://localhost:8000/docs](http://localhost:8000/docs)
- You should see the interactive API documentation (Swagger UI)
- Try the `/health` endpoint - should return `{"status": "healthy"}`

## Step 7: Start the Streamlit Frontend

```bash
# Open ANOTHER new terminal window/tab
# Activate venv
source venv/bin/activate

# Start Streamlit
streamlit run frontend/streamlit_app.py

# You should see:
# You can now view your Streamlit app in your browser.
# Local URL: http://localhost:8501
```

**The app should automatically open in your browser!** If not, navigate to [http://localhost:8501](http://localhost:8501)

## Step 8: Verify Everything Works

### Test 1: View Dashboard
- Click "Dashboard" in the sidebar
- You should see 1 business (the sample Coffee Shop)
- Statistics should show average prices

### Test 2: Manual Entry
1. Click "Add Business" in sidebar
2. Go to "Manual Entry" tab
3. Fill in:
   - Business Name: "Test Restaurant"
   - Industry: "Food & Beverage"
   - Asking Price: 300000
   - Annual Revenue: 600000
4. Click "Add Business"
5. Should see success message

### Test 3: Browse Businesses
- Click "Browse Businesses"
- You should now see 2 businesses
- Expand them to see details

### Test 4: Compare Businesses
- Click "Compare Businesses"
- Select both businesses
- Should see comparison table

### Test 5: URL Extraction (Optional - uses API credits)
1. Go to "Add Business" → "Extract from URL" tab
2. Try a business listing URL (e.g., from BizBuySell, Flippa, etc.)
3. Click "Extract Business Data"
4. Wait 10-20 seconds
5. Should see extracted data

**Note:** URL extraction will use ~$0.01-0.05 per extraction depending on page size.

## Common Issues and Solutions

### Issue: "Database connection failed"

```bash
# Check if PostgreSQL is running
docker ps | grep postgres

# If not running, start it
docker-compose up -d

# Wait 10 seconds and try again
```

### Issue: "ModuleNotFoundError"

```bash
# Make sure venv is activated
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

### Issue: "OpenAI API key not found"

```bash
# Check .env file exists
ls -la .env

# Check it has your key
cat .env | grep OPENAI_API_KEY

# Make sure it starts with sk-
```

### Issue: "Port 8000 already in use"

```bash
# Find and kill the process
lsof -ti:8000 | xargs kill -9

# OR use a different port
uvicorn backend.main:app --reload --port 8001
```

### Issue: "Cannot connect to Docker"

```bash
# Make sure Docker Desktop is running
# Start it from Applications

# Verify
docker ps

# Restart Docker if needed
```

## Stopping the Application

```bash
# Stop Streamlit: Press CTRL+C in its terminal

# Stop FastAPI: Press CTRL+C in its terminal

# Stop PostgreSQL:
docker-compose down

# To stop and remove all data:
docker-compose down -v
```

## Development Workflow

### Daily Development

```bash
# Start everything
docker-compose up -d  # Database
uvicorn backend.main:app --reload  # API (terminal 1)
streamlit run frontend/streamlit_app.py  # UI (terminal 2)

# Work on your code...

# Stop everything when done
# CTRL+C in both terminals
docker-compose down
```

### Running Tests

```bash
# Activate venv
source venv/bin/activate

# Run all tests
pytest

# Run with coverage
pytest --cov=backend tests/

# Run specific test file
pytest tests/test_api.py -v
```

### Database Operations

```bash
# Connect to PostgreSQL
docker exec -it bizacq_postgres psql -U bizacq_user -d bizacq_db

# Useful SQL commands:
# \dt                    -- List tables
# \d businesses         -- Describe businesses table
# SELECT * FROM businesses;  -- View all businesses
# \q                    -- Quit
```

### Resetting the Database

```bash
# Stop and remove database
docker-compose down -v

# Start fresh
docker-compose up -d

# Reinitialize
cd backend/db
python init_db.py
cd ../..
```

## Next Steps

Once you have Phase 1 running:

1. **Test with real business listings**
   - Find URLs from BizBuySell, Flippa, Empire Flippers
   - Test extraction quality
   - Note any issues

2. **Improve extraction prompts**
   - Edit `backend/prompts/extraction_prompt.py`
   - Test with edge cases
   - Iterate on prompt quality

3. **Add more manual entries**
   - Build up your test dataset
   - Test filtering and comparison features

4. **Plan Phase 2**
   - Document upload
   - Vector database integration
   - RAG implementation

## Getting Help

- **API Documentation**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Database Schema**: See `ARCHITECTURE.md`
- **Code Examples**: Check `tests/` directory

## Cost Tracking

Phase 1 development costs (approximate):

- URL extraction: $0.01-0.05 per page
- Testing 20 URLs: ~$0.50
- Development total: ~$5-10

Monitor your usage at [platform.openai.com/usage](https://platform.openai.com/usage)

## Troubleshooting Checklist

Before asking for help, verify:

- [ ] Python 3.11+ installed
- [ ] Virtual environment activated (see `(venv)` in prompt)
- [ ] All dependencies installed (`pip list`)
- [ ] `.env` file exists with valid API key
- [ ] Docker is running (`docker ps` works)
- [ ] PostgreSQL container is healthy (`docker ps | grep postgres`)
- [ ] Backend is running on port 8000
- [ ] Streamlit is running on port 8501
- [ ] No firewall blocking ports 8000, 8501, 5432

If all checks pass and you still have issues, check the error messages carefully - they usually point to the solution!
