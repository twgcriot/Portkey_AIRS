#!/bin/bash
# Web UI — start Portkey gateway first: ./run_gateway.sh (other terminal) or Docker in background
cd "$(dirname "$0")"
if [ -f cursor.env ]; then
  set -a
  # shellcheck source=/dev/null
  source cursor.env
  set +a
fi
if [ ! -d venv ]; then
  echo "Create venv first: python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt"
  exit 1
fi
# shellcheck source=/dev/null
source venv/bin/activate
exec python app.py
