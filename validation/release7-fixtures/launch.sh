#!/bin/bash
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
: "${GRIP_QA_RUNTIME_ROOT:=/workspace/shared/grip-qa-runtime-r7}"
grep -qx 'github_commit=9cefccb1eaa3251e68354bf8a61ac97c62e0c1fd' "$GRIP_QA_RUNTIME_ROOT/BUILD-ID.txt"
D=/workspace/shared/gripdev/debs/root
export GRIP_QA_RUNTIME_ROOT GRIP_QA_TOOL_PATH="$D/usr/lib/postgresql/17/bin:$D/usr/bin:$PATH" GRIP_QA_LIB_PATH="$D/usr/lib/x86_64-linux-gnu"
export GRIP_QA_CHILD_PATH="$PATH" CHROMIUM=/workspace/shared/gripdev/storefront-headless/chromium
export QA_WORKDIR="${QA_WORKDIR:-/workspace/shared/grip-qa-results/fixture-r7}"
exec bash "$HERE/qa-launch.sh" "$@"
