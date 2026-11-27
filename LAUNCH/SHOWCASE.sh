#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd -- "$SCRIPT_DIR/.." && pwd)"
SHOWCASE_DIR="$PROJECT_ROOT/showcase"
PORT="${SHOWCASE_PORT:-8080}"

if [[ ! -f "$SHOWCASE_DIR/index.html" ]]; then
  echo "Showcase website not found: $SHOWCASE_DIR/index.html"
  exit 1
fi

echo "Serving ENDO-TWIN NEXUS Showcase at http://localhost:$PORT/showcase/index.html"
cd "$PROJECT_ROOT"
python3 "$SHOWCASE_DIR/server.py" --port "$PORT" &
SERVER_PID=$!
trap 'kill $SERVER_PID 2>/dev/null || true' EXIT

sleep 1
URL="http://localhost:$PORT/showcase/index.html"
if command -v xdg-open >/dev/null 2>&1; then
  xdg-open "$URL" >/dev/null 2>&1 &
elif command -v firefox >/dev/null 2>&1; then
  firefox "$URL" >/dev/null 2>&1 &
elif command -v google-chrome-stable >/dev/null 2>&1; then
  google-chrome-stable "$URL" >/dev/null 2>&1 &
fi

echo "Open: $URL  (Ctrl+C to stop)"
wait "$SERVER_PID"
