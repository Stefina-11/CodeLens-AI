# CodeLens-AI

Lightweight, local, explainable AI-powered code reviewer for multiple languages. Runs fully offline, solo-developer friendly, and uses classical ML with SHAP for explainability.

## Features
- Static analysis (AST + libcst) for Python; generic heuristics for other languages
- Complexity metrics (radon) and security scanning (bandit for Python)
- Lightweight ML bug-proneness predictor (RandomForest) with SHAP explanations
- Suggested fixes (best-effort, explainable) and copy/apply UX
- FastAPI backend with OpenAPI docs and a minimal modern dark UI (Tailwind + vanilla JS)
- Tests (pytest), formatting (black, isort), and linting (ruff)

## Tech stack
- Language: Python 3.11+
- Analysis: ast, libcst, radon, bandit
- ML: scikit-learn (RandomForest), SHAP
- Backend: FastAPI
- Frontend: HTML, Tailwind CSS, vanilla JS
- Storage: SQLite (SQLAlchemy)
- Tooling: Poetry, Pytest, Ruff, Black, Isort, Loguru

## Quickstart (local)
1. Clone / extract project to your machine.
2. From project root:
   - Install dependencies: `poetry install`
   - Run tests: `poetry run pytest -q`
   - Run linter: `poetry run ruff check .`
   - Start server: `poetry run uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload`
3. Open the UI: http://127.0.0.1:8000 or http://127.0.0.1:8000/ui/index.html

## API
- GET /health — health check
- GET /metrics — simple service metrics
- POST /analyze-code — analyze code
  - Payload: { "code": "<source>", "language": "python" } (language optional, defaults to python)
  - Response: JSON with issues (type, severity, line, message, suggestion, fixed_code optional), complexity, security findings, ML prediction and SHAP explanation, scores (quality, maintainability, risk_level)

## Sample curl
```
curl -s -X POST "http://127.0.0.1:8000/analyze-code" -H "Content-Type: application/json" \
  -d '{"code":"def badName():\n    data = 0\n    while True:\n        data += 1\n","language":"python"}' | jq .
```

## Sample UI usage
1. Paste (or load) code in editor.
2. Select language from the dropdown (Python, JavaScript, Java, Go, C, C++, Rust, Other).
3. Click Analyze or press Ctrl/Cmd+Enter.
4. View issues, scores, ML prediction and SHAP explanations.
5. Use "Show Fix" to preview a suggested fix and "Copy Fix" to copy it to clipboard.

## Notes on fixes & scope
- Suggested fixes are best-effort, conservative, and explainable. They are not applied automatically.
- Deep, language-specific linting for non-Python languages would require adding language tools (e.g., ESLint, clang-tidy) which is left out to keep the project local and lightweight.

## Testing & Quality
- Run unit tests: `poetry run pytest -q`
- Formatting: `poetry run black .`
- Import sorting: `poetry run isort .`
- Linting: `poetry run ruff check .`

## Development
- The project uses Poetry for dependency management.
- To add or update dependencies: `poetry add <pkg>` or `poetry add --dev <pkg>`.
- Keep changes small, well-documented, and add tests for new rules/features.

## License
- MIT — fully open-source and local by design.

## Contact
- Repository author: solo developer; raise issues or PRs against this repository.
