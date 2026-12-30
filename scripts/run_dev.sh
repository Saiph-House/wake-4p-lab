#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "[run_dev] Starting FastAPI backend on http://127.0.0.1:8000 ..."
PYTHONPATH="$ROOT_DIR/backend/src" "$ROOT_DIR/backend/.venv/bin/uvicorn" wake_lab.api:app --host 127.0.0.1 --port 8000 &
API_PID=$!

cleanup() {
  echo "[run_dev] Stopping backend (PID $API_PID)..."
  kill "$API_PID" 2>/dev/null || true
}
trap cleanup EXIT

echo "[run_dev] Starting Vite frontend on http://127.0.0.1:5173 ..."
cd "$ROOT_DIR/frontend"
npm run dev
