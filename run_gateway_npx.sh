#!/bin/bash
# Start Portkey AI Gateway via Node (no Docker). Console: http://localhost:8787/public/
set -e
cd "$(dirname "$0")"

if ! command -v npx >/dev/null 2>&1; then
  echo "npx not found. Install Node.js from https://nodejs.org/ or start Docker Desktop and use ./run_gateway.sh"
  exit 1
fi

exec npx --yes @portkey-ai/gateway
