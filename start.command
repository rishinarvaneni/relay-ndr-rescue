#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"
if ! command -v node >/dev/null && [ -f "$HOME/.nvm/nvm.sh" ]; then
  source "$HOME/.nvm/nvm.sh"
fi
if ! [ -x .venv/bin/uvicorn ]; then
  if command -v uv >/dev/null; then
    uv venv --python 3.13
    uv pip install -r requirements.txt
  else
    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
  fi
fi
if ! [ -f web/dist/index.html ]; then (cd web && npm ci && npm run build); fi
PORT="${PORT:-8765}"
if curl -sf "http://127.0.0.1:$PORT/health" >/dev/null; then
  open "http://127.0.0.1:$PORT/"
  exit
fi
(sleep 2; open "http://127.0.0.1:$PORT/") &
exec .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port "$PORT" --no-access-log
