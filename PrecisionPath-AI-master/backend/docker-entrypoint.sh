#!/bin/bash
set -e

# Run migrations
echo "Running database migrations..."
python -m app.db.migrations

# Start the application
echo "Starting FastAPI application..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers ${WORKERS:-4} --proxy-headers --forwarded-allow-ips='*'
