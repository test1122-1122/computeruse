#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then python3 -m venv .venv; fi
if [ ! -x .venv/bin/uvicorn ]; then .venv/bin/python -m pip install -r requirements.txt; fi
if [ ! -f dist/index.html ]; then npm ci && npm run build; fi
exec .venv/bin/python app.py "$@"
