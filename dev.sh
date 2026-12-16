#!/usr/bin/env bash
# Entwicklungsserver starten (ohne venv-Abhängigkeit, sofern Pakete global da sind)
cd "$(dirname "$0")"
exec python3 -m uvicorn app.main:app --host 0.0.0.0 --port "${WEB_PORT:-8000}" --log-level info
