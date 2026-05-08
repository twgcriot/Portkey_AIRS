#!/bin/bash
# Stop Portkey gateway container and Flask UI
echo "Shutting down..."

if docker stop portkey-gateway 2>/dev/null; then
  echo "  Portkey gateway container stopped"
else
  echo "  Portkey gateway container was not running"
fi

if pkill -f "python app.py" 2>/dev/null || pkill -f "PortkeyDEMO/app.py" 2>/dev/null; then
  echo "  Web UI stopped"
else
  echo "  Web UI was not running (or different Python path)"
fi

echo "Done."
