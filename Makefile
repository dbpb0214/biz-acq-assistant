# Makefile for Business Acquisition Assistant
# Provides convenient commands for development

.PHONY: help install setup start stop test clean db-init db-reset

help:  ## Show this help message
	@echo "Business Acquisition Assistant - Development Commands"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-15s\033[0m %s\n", $$1, $$2}'

install:  ## Install Python dependencies
	pip install --upgrade pip
	pip install -r requirements.txt

setup: install  ## Complete setup (install + start db + init db)
	docker-compose up -d
	@echo "Waiting for PostgreSQL to be ready..."
	@sleep 5
	python -m backend.db.init_db

start:  ## Start all services (database, API, UI)
	@echo "Starting PostgreSQL..."
	docker-compose up -d
	@echo "Waiting for database..."
	@sleep 3
	@echo ""
	@echo "Start the API in one terminal: make run-api"
	@echo "Start the UI in another terminal: make run-ui"

stop:  ## Stop all services
	docker-compose down

run-api:  ## Run FastAPI backend
	uvicorn backend.main:app --reload --port 8000

run-ui:  ## Run Streamlit frontend
	streamlit run frontend/streamlit_app.py

test:  ## Run all tests
	pytest tests/ -v

test-coverage:  ## Run tests with coverage report
	pytest tests/ -v --cov=backend --cov-report=html
	@echo "Coverage report generated in htmlcov/index.html"

db-init:  ## Initialize database (create tables and sample data)
	python -m backend.db.init_db

db-reset:  ## Reset database (WARNING: destroys all data)
	docker-compose down -v
	docker-compose up -d
	@echo "Waiting for PostgreSQL..."
	@sleep 5
	python -m backend.db.init_db

db-shell:  ## Open PostgreSQL shell
	docker exec -it bizacq_postgres psql -U bizacq_user -d bizacq_db

clean:  ## Clean up temporary files and caches
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache
	rm -rf htmlcov
	rm -f .coverage
	rm -f test.db

lint:  ## Run code linting (if you add black/flake8 later)
	@echo "Linting not configured yet. Install black and flake8 if needed."

dev:  ## Quick start for development (setup + start services)
	make setup
	@echo ""
	@echo "✓ Setup complete!"
	@echo ""
	@echo "Now open two terminals and run:"
	@echo "  Terminal 1: make run-api"
	@echo "  Terminal 2: make run-ui"

check:  ## Health check all services
	@echo "Checking Docker..."
	@docker ps | grep bizacq_postgres && echo "✓ PostgreSQL running" || echo "✗ PostgreSQL not running"
	@echo ""
	@echo "Checking API..."
	@curl -s http://localhost:8000/health > /dev/null && echo "✓ API running" || echo "✗ API not running"
	@echo ""
	@echo "Checking UI..."
	@curl -s http://localhost:8501 > /dev/null && echo "✓ UI running" || echo "✗ UI not running"
