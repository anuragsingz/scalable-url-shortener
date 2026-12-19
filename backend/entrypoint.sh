#!/bin/sh
set -e

echo "Running Alembic database migrations..."
alembic upgrade head

PORT="${PORT:-8000}"
WORKERS="${WEB_CONCURRENCY:-2}"

echo "Starting Uvicorn on port ${PORT} with ${WORKERS} worker(s)..."
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT}" --workers "${WORKERS}" --proxy-headers
