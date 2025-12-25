#!/usr/bin/env bash
# Start the API locally (requires poetry & uvicorn)
poetry install
poetry run uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
