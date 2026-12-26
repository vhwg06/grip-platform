#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
VITE_API_MODE=live GRIP_API_PROXY_TARGET=http://127.0.0.1:18080 node_modules/.bin/vite --host 127.0.0.1 --port 5284 > /workspace/shared/grip-admin-live-vite.log 2>&1 & v=$!
trap 'kill "$v" 2>/dev/null || true' EXIT
sleep 2
GRIP_URL=http://127.0.0.1:5284/ BROWSER_PATH=/workspace/shared/grip-test-browsers/chromium node tests/admin-live-browser.cjs
