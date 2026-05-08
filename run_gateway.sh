#!/bin/bash
# Start Portkey AI Gateway (Docker). Console: http://localhost:8787/public/
set -e
cd "$(dirname "$0")"

if ! command -v docker >/dev/null 2>&1; then
  echo "Docker CLI not found. Use Node instead:  ./run_gateway_npx.sh"
  exit 1
fi

if ! docker info >/dev/null 2>&1; then
  cat <<'MSG'
Cannot connect to the Docker daemon (e.g. missing docker.sock).

Fix (macOS):
  • Open Docker Desktop and wait until it says "Docker Desktop is running".
  • If you do not use Docker, start the gateway without it:
      ./run_gateway_npx.sh

Then run this script again.
MSG
  exit 1
fi

docker rm -f portkey-gateway 2>/dev/null || true
exec docker run --rm --name portkey-gateway -p 8787:8787 portkeyai/gateway:latest
