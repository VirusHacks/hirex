#!/usr/bin/env bash
# One-command local start: infrastructure in Docker, app processes on the host (fastest dev loop).
set -euo pipefail
cd "$(dirname "$0")"
[ -f backend/.env ] || { echo "Missing backend/.env (copy backend/.env.example)"; exit 1; }
[ -f frontend/.env.local ] || { echo "Missing frontend/.env.local (copy frontend/.env.example)"; exit 1; }
docker compose up -d mongo qdrant
if [ ! -d backend/.venv ]; then
  uv venv -p 3.12 backend/.venv && uv pip install -p backend/.venv/bin/python -r backend/requirements.txt
fi
[ -d frontend/node_modules ] || (cd frontend && npm ci --legacy-peer-deps)
trap 'kill 0' EXIT
(cd backend && .venv/bin/uvicorn hirex.api:app --port 8000) &
(cd frontend && npm run dev) &
echo "AI service http://localhost:8000/health · Web http://localhost:3000"
wait
