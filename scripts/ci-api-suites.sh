#!/bin/bash
set -euo pipefail
source "$(dirname "$0")/ci-fixture.sh"
cd "$repo_root/backend"

# Upgrade scenarios have their own two-phase runner. The browser seed is a helper.
shopt -s nullglob globstar
suites=()
for suite in tests/**/*.py; do
    case "$suite" in
        tests/catalog_browser_seed.py|*_upgrade.py|*/__init__.py) continue ;;
    esac
    suites+=("$suite")
done
if (( ${#suites[@]} == 0 )); then
    echo 'No HTTP acceptance suites found under backend/tests.' >&2
    exit 1
fi

fixture_dir=$(mktemp -d)
trap 'rm -rf -- "$fixture_dir"' EXIT

run_suite() (
    trap fixture_stop_api EXIT
    export GRIP_SANDBOX_TENDER="$2"
    fixture_reset &&
    fixture_credentials &&
    fixture_provision "$GRIP_PROVISION_BIN" "$GRIP_TEST_PASSWORD" "$GRIP_TEST_EMAIL" &&
    fixture_start_api target/debug/grip-api &&
    python3 "$1"
)

failed=0
for suite in "${suites[@]}"; do
    echo "=== $suite ==="
    run_suite "$suite" false || failed=1
    if [[ "$suite" == tests/sandbox_payment_acceptance.py ]]; then
        echo "=== $suite (simulated payments enabled) ==="
        run_suite "$suite" true || failed=1
    fi
done
exit "$failed"
