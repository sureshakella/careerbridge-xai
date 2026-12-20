#!/usr/bin/env bash
set -e

cd "$(dirname "$0")/.."

if [ ! -f "data/careerbridge.db" ]; then
  echo "Seeding local SQLite database..."
  python backend/scripts/seed_jobs.py
fi

if [ ! -f "models/jobs.faiss" ]; then
  echo "Building FAISS vector index..."
  python backend/scripts/build_index.py
fi

echo "Starting CareerBridge XAI at http://127.0.0.1:8000"
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000