# CodeLens AI

CodeLens AI analyzes Python code for complexity, maintainability, and security issues, helping developers understand and improve code quality quickly.

## Features
- Cyclomatic complexity per-function and total
- Maintainability index calculations
- Security issue detection (Bandit integration)
- Simple programmatic API for embedding in tools or CI

## Quickstart

Prerequisites
- Python 3.8+
- Optional: Poetry (used in some workflows) and Bandit for security scanning

Install
- Using pip (recommended if `requirements.txt` exists):
  python -m venv .venv
  source .venv/bin/activate
  pip install -r requirements.txt

- Using Poetry:
  poetry install

Run tests
- Run the test suite with pytest:
  pytest

Security scanning (Bandit)
- Install Bandit: pip install bandit
- Run: bandit -r path/to/package -f json

## Usage
Example (Python):
```python
from codelens_ai.core.metrics_analyzer import MetricsAnalyzer

code = """
def add(a, b):
    return a + b
"""
analyzer = MetricsAnalyzer(code)
results = analyzer.analyze()
print(results["complexity_metrics"])
print(results["security_issues"])
```

## TypeScript CLI & Make integration

A minimal TypeScript CLI is included to demonstrate calling the Python analyzer from Node.

Setup
- Install Python deps (if any) and Node deps:
  make setup-python
  make setup-node

Build the TypeScript CLI
  make build

Run the full project (build + Python setup + sample analysis)
  make run

You can also call the CLI directly after building:
  npm run build
  npm run analyze -- path/to/file.py

This setup allows CI or tools written in Node/TypeScript to invoke the Python analyzer easily.

## Web UI

Run a small web interface for quick, local analysis:

1. Prepare Python deps:
   make setup-python

2. Start the web app:
   make run-web
   # then open http://localhost:5000 in your browser

The UI accepts pasted Python code and shows complexity and security results as JSON.

## Contributing
- Open an issue to discuss significant changes.
- Create feature branches and open pull requests with tests.
- Keep changes focused and include tests for new behavior.

## License
This project is licensed under the MIT License — see the LICENSE file for details.

## Contact
For questions or help, open an issue in the repository.
