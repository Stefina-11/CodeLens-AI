.PHONY: all setup-python setup-node build test run run-web clean

all: build

setup-python:
	@echo "Installing Python deps (if requirements.txt present)..."
	@test -f requirements.txt && pip install -r requirements.txt || echo "no requirements.txt, skipping"

setup-node:
	@echo "Installing Node deps..."
	@test -f package.json && npm install || echo "no package.json found"

build: setup-node
	npm run build

test: setup-python
	@echo "Running Python tests..."
	pytest -q

run: build setup-python
	@echo "Run example analysis on tests/test_metrics_analyzer.py"
	npm run analyze -- tests/test_metrics_analyzer.py

run-web: setup-python
	@echo "Starting web UI at http://localhost:5000"
	python -m codelens_ai.webapp

clean:
	@echo "Cleaning build artifacts..."
	rm -rf dist node_modules .venv __pycache__ *.pyc
