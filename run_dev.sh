#!/usr/bin/env bash
set -euo pipefail

# Override default ports to avoid conflicts with other dev environments
: "${NEXT_PORT:=3001}"
: "${API_PORT:=9001}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
API_DIR="$SCRIPT_DIR/apps/api"
WEB_DIR="$SCRIPT_DIR/apps/web"
VENV_DIR="$SCRIPT_DIR/.venv"

# --- Helpers ---
kill_port() {
  local port="$1"
  local pids
  pids="$(lsof -t -i :"$port" 2>/dev/null || true)"
  if [[ -n "$pids" ]]; then
    echo "Killing existing process(es) on port $port (pids: $pids) ..."
    echo "$pids" | xargs kill -9 2>/dev/null || true
    sleep 0.5
  fi
}

# --check: verify both endpoints respond then exit
if [[ "${1:-}" == "--check" ]]; then
  ok=true
  if ! curl -sf "http://localhost:$API_PORT/health" > /dev/null 2>&1; then
    echo "API not responding on port $API_PORT"
    ok=false
  fi
  if ! curl -sf "http://localhost:$NEXT_PORT" > /dev/null 2>&1; then
    echo "Web not responding on port $NEXT_PORT"
    ok=false
  fi
  $ok && echo "All up." || { echo "Some services down."; exit 1; }
  exit 0
fi

echo "=== Barcode Lookup ERP Fallback — Dev Mode ==="
echo "API will run on port $API_PORT"
echo "Web will run on port $NEXT_PORT"
echo ""

# --- Port cleanup ---
kill_port "$API_PORT"
kill_port "$NEXT_PORT"

# --- Backend setup ---
if [[ ! -d "$VENV_DIR" ]]; then
  echo "Creating uv venv at $VENV_DIR ..."
  uv venv "$VENV_DIR" --python 3.12
fi

source "$VENV_DIR/bin/activate"
uv pip install -r "$API_DIR/requirements.txt" -q

# --- Start API ---
cd "$API_DIR"
PYTHONPATH="$API_DIR" uvicorn app.main:app \
  --host 0.0.0.0 \
  --port "$API_PORT" \
  --reload &
API_PID=$!

echo "Started API (pid $API_PID) on http://localhost:$API_PORT"

# --- Start Web ---
cd "$WEB_DIR"
pnpm install
NEXT_PUBLIC_API_URL="http://localhost:$API_PORT" pnpm dev --port "$NEXT_PORT" &
WEB_PID=$!

echo "Started Web (pid $WEB_PID) on http://localhost:$NEXT_PORT"
echo ""

# --- Cleanup ---
cleanup() {
  echo ""
  echo "Shutting down..."
  kill "$WEB_PID" 2>/dev/null || true
  kill "$API_PID" 2>/dev/null || true
  wait
  echo "Done."
}
trap cleanup INT TERM EXIT

wait
