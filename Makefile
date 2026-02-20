VENV := .venv
PYTHON := $(VENV)/bin/python
PIP := $(VENV)/bin/pip

.PHONY: setup test lint fetch-data load-events backtest clean

setup:
	$(PIP) install -e ".[dev]"

test:
	$(PYTHON) -m pytest tests/ -v --tb=short --cov=src --cov-report=term-missing

lint:
	$(VENV)/bin/ruff check src/ tests/
	$(VENV)/bin/mypy src/

fetch-data:
	$(PYTHON) scripts/fetch_historical.py

load-events:
	$(PYTHON) scripts/load_events.py

backtest:
	$(PYTHON) scripts/run_backtest.py

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	rm -rf .coverage htmlcov/ dist/ build/ *.egg-info/
