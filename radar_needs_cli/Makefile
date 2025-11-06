.PHONY: help setup install format lint test clean run db-init demo

help:  ## Show this help message
	@echo "Available commands:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

setup:  ## Create virtual environment and install dependencies
	@echo "Setting up project..."
	@if ! command -v poetry &> /dev/null; then \
		echo "Poetry not found. Installing..."; \
		curl -sSL https://install.python-poetry.org | python3 -; \
	fi
	poetry install
	@echo "Downloading spaCy models..."
	poetry run python -m spacy download en_core_web_sm
	poetry run python -m spacy download es_core_news_sm
	@if [ ! -f .env ]; then \
		echo "Creating .env from .env.example..."; \
		cp .env.example .env; \
	fi
	@echo "Setup complete! Edit .env with your API credentials."

install:  ## Install dependencies only
	poetry install

install-all:  ## Install with all optional dependencies
	poetry install -E all

format:  ## Format code with black and ruff
	poetry run black src/ tests/
	poetry run ruff check --fix src/ tests/

lint:  ## Lint code with ruff and mypy
	poetry run ruff check src/ tests/
	poetry run mypy src/

test:  ## Run tests with pytest
	poetry run pytest

test-cov:  ## Run tests with coverage report
	poetry run pytest --cov=src/radar --cov-report=html --cov-report=term

clean:  ## Clean cache and build artifacts
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	rm -rf dist/ build/ .coverage htmlcov/ .mypy_cache/

db-init:  ## Initialize database
	poetry run radar db init

db-migrate:  ## Run database migrations
	poetry run radar db migrate

db-reset:  ## Reset database (WARNING: deletes all data)
	@echo "WARNING: This will delete all data. Press Ctrl+C to cancel, or Enter to continue..."
	@read dummy
	rm -f radar.db
	poetry run radar db init

run:  ## Run interactive radar scan
	poetry run radar run

demo:  ## Run demo with example keywords
	@echo "Running demo with sample keywords..."
	poetry run radar db init
	poetry run radar keywords add --kw "habit tracker" --kw "expense splitting" --kw "AI productivity"
	poetry run radar ingest --source reddit --kw "habit tracker" --since 7d --limit 50
	poetry run radar analyze --window 7d --top 10

dev:  ## Run in development mode with auto-reload
	poetry run watchmedo auto-restart --directory=src --pattern=*.py --recursive -- python -m radar.cli run

shell:  ## Open IPython shell with project context
	poetry run ipython

install-hooks:  ## Install pre-commit hooks
	poetry run pre-commit install

check:  ## Run all checks (format, lint, test)
	$(MAKE) format
	$(MAKE) lint
	$(MAKE) test
