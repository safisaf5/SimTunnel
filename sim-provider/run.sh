#!/usr/bin/env bash
# Lance l'app SIM provider (interface web + API) sur CET ordinateur (le Mac).
# Interface : http://127.0.0.1:8765
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="$HERE/.venv"

if [ ! -d "$VENV" ]; then
  python3 -m venv "$VENV"
  "$VENV/bin/pip" install -q --upgrade pip
  "$VENV/bin/pip" install -q -r "$HERE/requirements.txt"
fi

HOST="${SIMPROVIDER_HOST:-127.0.0.1}"
PORT="${SIMPROVIDER_WEB_PORT:-8765}"
echo "SIM provider : http://$HOST:$PORT"
cd "$HERE"
exec "$VENV/bin/uvicorn" provider.main:app --host "$HOST" --port "$PORT"
