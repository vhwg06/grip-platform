#!/bin/bash
set -euo pipefail
source "$(dirname "$0")/ci-fixture.sh"
cd "$repo_root/backend"

# Use the immutable pre-migration source documented by each regression.
# The second phase uses the candidate currently under test.
declare -A history=(
    [tests/business_pack_upgrade.py]='c77dfa8019f375379ccb747024e72a135740a651 r8 r9'
    [tests/catalog_pack_upgrade.py]='f3d56fe12b33ee1894b72a0c5526f2099f9f7a05 r9 r10'
    [tests/catalog_warranty_upgrade.py]='93c9d53cd81ba9113e43922ea4b4cefa4a54a074 r10 r11'
    [tests/order_email_snapshot_upgrade.py]='b00340ddda739608a66653c353ac2513c97e1221 r21 r22'
)
fixture_dir=$(mktemp -d)
trap 'rm -rf -- "$fixture_dir"' EXIT
shopt -s globstar nullglob
suites=(tests/**/*_upgrade.py)
if (( ${#suites[@]} == 0 )); then
    echo 'No database upgrade regressions found.' >&2
    exit 1
fi

run_upgrade() (
    trap fixture_stop_api EXIT
    suite=$1
    if [[ -z "${history[$suite]:-}" ]]; then
        echo "Missing historical revision and phases for $suite" >&2
        exit 1
    fi
    read -r revision before after <<<"${history[$suite]}"
    old_source="$fixture_dir/$before"
    mkdir -p "$old_source" &&
    git -C "$repo_root" archive "$revision" backend | tar -x -C "$old_source" &&
    # Archive mtimes predate the cached executables. Force the project crates
    # to rebuild for this revision while keeping shared dependency artifacts.
    cargo +stable clean -p grip-api --manifest-path "$old_source/backend/Cargo.toml" --target-dir "$fixture_dir/target" &&
    cargo +stable build --locked --bins --manifest-path "$old_source/backend/Cargo.toml" --target-dir "$fixture_dir/target" ||
        exit 1

    export QA_UPGRADE_STATE="$fixture_dir/state.json"
    export GRIP_SANDBOX_TENDER=false
    export GRIP_PROVISION_BIN="$fixture_dir/target/debug/grip-provision"
    fixture_reset &&
    fixture_credentials &&
    fixture_provision "$GRIP_PROVISION_BIN" "$GRIP_TEST_PASSWORD" "$GRIP_TEST_EMAIL" &&
    fixture_start_api "$fixture_dir/target/debug/grip-api" &&
    QA_UPGRADE_PHASE="$before" python3 "$suite" || exit 1
    fixture_stop_api

    fixture_start_api target/debug/grip-api &&
    QA_UPGRADE_PHASE="$after" python3 "$suite"
)
failed=0
for suite in "${suites[@]}"; do
    echo "=== $suite ==="
    run_upgrade "$suite" || failed=1
done
exit "$failed"
