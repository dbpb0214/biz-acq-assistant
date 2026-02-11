# Business Acquisition Assistant - Phase 1 MVP

AI-powered system to aggregate, analyze, and compare small businesses for acquisition.

## Features (Phase 1)

- URL ingestion with LLM-powered data extraction
- PostgreSQL storage for structured business data
- SQL-based querying and comparison
- Streamlit UI for adding businesses and viewing data
- Manual entry fallback

## Tech Stack

- **Backend**: Python 3.11+, FastAPI
- **Database**: PostgreSQL 16
- **AI**: OpenAI GPT-4 Turbo
- **Frontend**: Streamlit
- **Web Scraping**: requests, BeautifulSoup4

## Project Structure

```
biz-acq-assistant-ai/
├── backend/
│   ├── api/              # FastAPI endpoints
│   ├── db/               # Database models and connection
│   ├── services/         # Business logic (extraction, queries)
│   ├── prompts/          # LLM prompt templates
│   └── main.py           # FastAPI app entry point
├── frontend/
│   └── streamlit_app.py  # Streamlit UI
├── tests/                # Test suite
├── docker-compose.yml    # PostgreSQL container
├── requirements.txt      # Python dependencies
└── .env.example          # Environment variables template
```

## Quick Start

### 1. Prerequisites

- Python 3.11+
- Docker & Docker Compose
- OpenAI API key

### 2. Setup

```bash
# Clone and navigate to project
cd biz-acq-assistant-ai

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Setup environment variables
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# Start PostgreSQL
docker-compose up -d

# Initialize database
python backend/db/init_db.py
```

### 3. Run the Application

```bash
# Terminal 1: Start FastAPI backend
uvicorn backend.main:app --reload --port 8000

# Terminal 2: Start Streamlit frontend
streamlit run frontend/streamlit_app.py
```

Access the app at `http://localhost:8501`

## Development

### Running Tests

```bash
pytest tests/ -v
```

### Database Migrations

```bash
# Connect to PostgreSQL
docker exec -it bizacq_postgres psql -U bizacq_user -d bizacq_db

# Run custom SQL
\i backend/db/init.sql
```

## API Documentation

Once the backend is running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Environment Variables

See [.env.example](.env.example) for all required configuration.

## Roadmap

- **Phase 1** (Current): URL extraction, PostgreSQL, basic queries
- **Phase 2**: RAG with vector DB, document upload
- **Phase 3**: Screenshot extraction, hybrid queries
- **Phase 4**: Production polish and deployment

## License

MIT
