#!/bin/bash
# Shared fixture for GitHub-hosted integration jobs. All callers use their own
# runner service containers. Check the connection settings before any reset.
if [[ "${GITHUB_ACTIONS:-}" != true ||
      "${DATABASE_URL:-}" != 'postgresql://grip:ephemeral_ci_only@127.0.0.1:5432/grip_test' ||
      "${REDIS_URL:-}" != 'redis://127.0.0.1:6379/0' ]]; then
    echo 'The CI fixture requires dedicated loopback PostgreSQL and Redis services.' >&2
    return 2
fi

repo_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
export GRIP_TEST_API=http://127.0.0.1:18080/api/v1
export GRIP_TEST_EMAIL=integration@example.test
export GRIP_PROVISION_BIN="$repo_root/backend/target/debug/grip-provision"
export BIND_ADDR=127.0.0.1:18080 COOKIE_SECURE=false

fixture_reset() {
    dropdb --if-exists -h 127.0.0.1 -p 5432 -U grip grip_test &&
    createdb -h 127.0.0.1 -p 5432 -U grip grip_test &&
    redis-cli -e -h 127.0.0.1 -p 6379 -n 0 FLUSHDB >/dev/null
}

fixture_credentials() {
    ADMIN_TOKEN=$(openssl rand -hex 32) &&
    ADMIN_SUPPORT_TOKEN=$(openssl rand -hex 32) &&
    GRIP_TEST_PASSWORD=$(openssl rand -hex 20) || return 1
    export ADMIN_TOKEN ADMIN_SUPPORT_TOKEN GRIP_TEST_PASSWORD
    for secret in "$ADMIN_TOKEN" "$ADMIN_SUPPORT_TOKEN" "$GRIP_TEST_PASSWORD"; do
        echo "::add-mask::$secret"
    done
}

fixture_provision() {
    printf '%s\n' "$2" | "$1" "$3" 'Synthetic CI account'
}

fixture_start_api() {
    "$1" >"$fixture_dir/api.log" 2>&1 &
    api_pid=$!
    if ! curl --retry 30 --retry-delay 1 --retry-connrefused -fsS http://127.0.0.1:18080/readyz >/dev/null; then
        cat "$fixture_dir/api.log" >&2
        return 1
    fi
}

fixture_stop_api() {
    if [[ -n "${api_pid:-}" ]]; then
        kill "$api_pid" 2>/dev/null || true
        wait "$api_pid" 2>/dev/null || true
        api_pid=
    fi
}
