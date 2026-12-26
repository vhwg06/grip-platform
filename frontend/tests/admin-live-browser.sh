#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
port="${GRIP_TEST_PORT:-5284}"
log="$(mktemp -t grip-admin-vite.XXXXXX)"
VITE_API_MODE=live GRIP_API_PROXY_TARGET="${GRIP_API_PROXY_TARGET:-http://127.0.0.1:18080}" node_modules/.bin/vite --host 127.0.0.1 --port "$port" --strictPort > "$log" 2>&1 & v=$!
trap 'kill "$v" 2>/dev/null || true; printf "Vite log: %s\n" "$log"' EXIT
sleep 2
export GRIP_URL="http://127.0.0.1:$port/"
export BROWSER_PATH="${GRIP_CHROMIUM:-${BROWSER_PATH:-}}"
node tests/admin-live-browser.cjs
