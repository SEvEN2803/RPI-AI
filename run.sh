#!/usr/bin/env bash
# Schnellstart (manuell, ohne systemd)
cd "$(dirname "$0")"
if [ ! -d venv ]; then
  echo "venv fehlt – bitte zuerst ./setup_pi.sh ausführen."
  exit 1
fi
exec ./venv/bin/uvicorn app.main:app --host "${WEB_HOST:-0.0.0.0}" --port "${WEB_PORT:-8000}" --log-level info
