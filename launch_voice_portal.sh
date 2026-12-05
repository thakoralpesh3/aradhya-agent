#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT="${PORT:-8080}"

PY="$DIR/.venv/bin/python"
[ -x "$PY" ] || PY="python3"

echo "Starting Aradhya 24/7 Voice Portal on port $PORT..."
cd "$DIR/cloud_mobile_bridge"
"$PY" mobile_agent_server.py &
SERVER_PID=$!
trap 'kill "$SERVER_PID" 2>/dev/null || true' EXIT

sleep 2
if command -v cloudflared >/dev/null 2>&1; then
  echo "Opening HTTPS tunnel via cloudflared (required for Vivo Chrome mic access)..."
  cloudflared tunnel --url "http://127.0.0.1:$PORT"
else
  echo "Local URL: http://127.0.0.1:$PORT"
  wait "$SERVER_PID"
fi
