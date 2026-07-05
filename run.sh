#!/usr/bin/env bash
# Vimarsh — start the local web app on http://localhost:8000
set -euo pipefail

cd "$(dirname "$0")"

if [ ! -x .venv/bin/uvicorn ]; then
  echo "No virtualenv found. Run ./setup.sh first." >&2
  exit 1
fi

echo "Vimarsh is starting on http://localhost:8000  (Ctrl+C to stop)"
exec ./.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 "$@"
