#!/bin/bash
# Destructive reset is limited to dedicated ephemeral Actions service containers.
set -euo pipefail
if [ "${GITHUB_ACTIONS:-}" != true ] || [ "${GRIP_CI_DISPOSABLE:-}" != yes ] ||
   [ "$DATABASE_URL" != 'postgresql://grip:ephemeral_ci_only@127.0.0.1:5432/grip_test' ] ||
   [ "$REDIS_URL" != 'redis://127.0.0.1:6379/0' ]; then
 echo 'Refusing to reset anything outside dedicated Actions test services.' >&2; exit 2
fi
export GRIP_TEST_API=http://127.0.0.1:18080/api/v1 GRIP_TEST_EMAIL=integration@example.test GRIP_PROVISION_BIN="$PWD/target/debug/grip-provision"
suites=(acceptance.py pickup_address_acceptance.py checkout_repair5.py catalog_readiness_live.py catalog_model_semantics_live.py catalog_residual_acceptance.py catalog_pack_drift_acceptance.py catalog_warranty_acceptance.py business_drafts_acceptance.py business_pack_acceptance.py staff_principals_acceptance.py accountbiz-e2e.py catalog_public_acceptance.py catalog_dimensions_acceptance.py catalog_refs_live.py commerce_extra_acceptance.py content_acceptance.py promotions_live.py sandbox_payment_acceptance.py)
one() (
 set -euo pipefail
 suite="$1"; tender="$2"
 export GRIP_SANDBOX_TENDER="$tender"
 # No other database/user or Redis instance can be targeted by these literals.
 dropdb --if-exists -h 127.0.0.1 -p 5432 -U grip grip_test || exit 1
 createdb -h 127.0.0.1 -p 5432 -U grip grip_test || exit 1
 redis-cli -h 127.0.0.1 -p 6379 -n 0 FLUSHDB >/dev/null || exit 1
 export ADMIN_TOKEN="$(openssl rand -hex 32)" ADMIN_SUPPORT_TOKEN="$(openssl rand -hex 32)" GRIP_TEST_PASSWORD="$(openssl rand -hex 20)"
 for x in "$ADMIN_TOKEN" "$ADMIN_SUPPORT_TOKEN" "$GRIP_TEST_PASSWORD";do echo "::add-mask::$x";done
 printf '%s' "$GRIP_TEST_PASSWORD" | "$GRIP_PROVISION_BIN" "$GRIP_TEST_EMAIL" "Synthetic CI account" || exit 1
 target/debug/grip-api >/tmp/grip-ci-api.log 2>&1 & api=$!
 trap 'kill "$api" 2>/dev/null || true; wait "$api" 2>/dev/null || true' EXIT
 curl --retry 20 --retry-delay 1 --retry-connrefused -fsS http://127.0.0.1:18080/readyz || exit 1
 test -f "tests/$suite" || exit 1
 python3 "tests/$suite"
)
failed=0
for suite in "${suites[@]}";do
 tender=false
 [ "$suite" != sandbox_payment_acceptance.py ] || tender=true
 echo "=== $suite (sandbox=$tender) ==="
 if one "$suite" "$tender";then echo 'PASS';else echo 'FAIL';failed=1;fi
done
echo '=== sandbox disabled default ==='
if one sandbox_payment_acceptance.py false;then echo PASS;else echo FAIL;failed=1;fi
exit "$failed"
