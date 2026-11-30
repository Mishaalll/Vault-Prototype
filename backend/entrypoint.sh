#!/bin/sh
set -e
echo "Running seed..."
python /app/backend/seed.py
echo "Starting Flask..."
exec python /app/src/app.py
