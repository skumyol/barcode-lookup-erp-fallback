#!/usr/bin/env bash
set -euo pipefail

# Production startup script for Barcode Lookup ERP Fallback
# Usage:
#   ./run_prod.sh           — Build and start with docker-compose
#   ./run_prod.sh --check   — Verify services are responding
#   ./run_prod.sh --down    — Stop services

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
API_DIR="$SCRIPT_DIR/apps/api"
WEB_DIR="$SCRIPT_DIR/apps/web"

# --- Check mode ---
if [[ "${1:-}" == "--check" ]]; then
  ok=true
  if ! curl -sf "http://localhost:9000/health" > /dev/null 2>&1; then
    echo "API not responding on port 9000"
    ok=false
  fi
  if ! curl -sf "http://localhost:9001" > /dev/null 2>&1; then
    echo "Web not responding on port 9001"
    ok=false
  fi
  $ok && echo "All services up." || { echo "Some services down."; exit 1; }
  exit 0
fi

if [[ "${1:-}" == "--down" ]]; then
  echo "Stopping services..."
  cd "$SCRIPT_DIR"
  docker compose down
  echo "Done."
  exit 0
fi

# --- Validate env ---
if [[ ! -f "$API_DIR/.env" ]]; then
  echo "Error: $API_DIR/.env not found. Copy from .env.example and configure your API keys."
  exit 1
fi

echo "=== Barcode Lookup — Production Deploy ==="
echo ""

# --- Docker Compose build & up ---
cd "$SCRIPT_DIR"
echo "Building and starting services..."
docker compose up --build -d

echo ""
echo "Services starting..."
sleep 5

if ./run_prod.sh --check; then
  echo ""
  echo "================================================"
  echo "  API:   http://localhost:9000"
  echo "  Web:   http://localhost:9001"
  echo "  Health: http://localhost:9000/health"
  echo "================================================"
else
  echo ""
  echo "Services did not come up cleanly. Check logs:"
  echo "  docker compose logs -f api"
  echo "  docker compose logs -f web"
fi
