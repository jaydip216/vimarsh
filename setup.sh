#!/usr/bin/env bash
# Vimarsh setup — creates a virtualenv and installs dependencies.
# Requires Python 3.10+ (the Claude Agent SDK does not support 3.9 or older).
set -euo pipefail

cd "$(dirname "$0")"

# --- Find a Python 3.10+ interpreter ---------------------------------------
find_python() {
  for cand in python3.13 python3.12 python3.11 python3.10 python3 python; do
    if command -v "$cand" >/dev/null 2>&1; then
      if "$cand" -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)' 2>/dev/null; then
        echo "$cand"; return 0
      fi
    fi
  done
  return 1
}

PY="$(find_python)" || {
  echo "ERROR: Python 3.10+ is required but was not found." >&2
  echo "Install it (e.g. 'brew install python@3.12' on macOS) and re-run ./setup.sh" >&2
  exit 1
}
echo "Using $($PY --version) at $(command -v "$PY")"

# --- Virtualenv + deps ------------------------------------------------------
if [ ! -d .venv ]; then
  echo "Creating virtual environment (.venv)…"
  "$PY" -m venv .venv
fi

# shellcheck disable=SC1091
./.venv/bin/python -m pip install --upgrade pip >/dev/null
echo "Installing dependencies…"
./.venv/bin/python -m pip install -r requirements.txt

# --- claude.ai login check --------------------------------------------------
echo
if command -v claude >/dev/null 2>&1; then
  if claude auth status --json 2>/dev/null | grep -q '"loggedIn": *true'; then
    echo "✓ Claude Code is installed and you are signed in."
  else
    echo "⚠  Claude Code is installed but you are not signed in."
    echo "   Run:  claude auth login"
  fi
else
  echo "⚠  Claude Code CLI not found on PATH."
  echo "   Install it from https://claude.com/claude-code, then run: claude auth login"
fi

echo
echo "Setup complete. Start the app with:  ./run.sh"
echo "(Tip: if you use 'uv', you can instead run 'uv run uvicorn app.main:app'.)"
