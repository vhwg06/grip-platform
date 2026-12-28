#!/bin/bash
# Developer synthetic fixtures only; never expose this environment to independent QA.
set -euo pipefail
D=/workspace/shared/gripdev
. "$D/env"
ROOT="${GRIP_TEST_ROOT:?explicit isolated source root required}"
BIN="${GRIP_TEST_BIN_DIR:?explicit frozen test binary directory required}"
PG_PORT="${GRIP_PG_PORT:-15432}"; REDIS_PORT="${GRIP_REDIS_PORT:-16379}"
API_PORT="${GRIP_API_PORT:-18080}"; WEB_PORT="${GRIP_TEST_PORT:-5197}"
RUNDIR=$(mktemp -d "$D/dev-run-XXXXXX");chmod 700 "$RUNDIR"
pg='';rd='';api=''
cleanup(){ for p in "$api" "$rd" "$pg"; do [ -z "$p" ] || kill "$p" 2>/dev/null || true;done;for p in "$api" "$rd" "$pg";do [ -z "$p" ] || wait "$p" 2>/dev/null || true;done;python3 - "$RUNDIR" <<'PY'
import pathlib,shutil,sys
p=pathlib.Path(sys.argv[1]).resolve()
if p.parent==pathlib.Path('/workspace/shared/gripdev') and p.name.startswith('dev-run-'):shutil.rmtree(p)
PY
}
trap cleanup EXIT
export PGPASSWORD="$(openssl rand -hex 24)"
printf '%s\n' "$PGPASSWORD" > "$RUNDIR/pgpass";chmod 600 "$RUNDIR/pgpass"
initdb -D "$RUNDIR/pg" --auth-local=trust --auth-host=scram-sha-256 --pwfile="$RUNDIR/pgpass" -U grip --encoding UTF8 --locale=C > "$RUNDIR/init.log"
postgres -D "$RUNDIR/pg" -c unix_socket_directories='' -c listen_addresses=127.0.0.1 -p "$PG_PORT" > "$RUNDIR/pg.log" 2>&1 & pg=$!
REDISPASS="$(openssl rand -hex 24)"
redis-server --bind 127.0.0.1 --port "$REDIS_PORT" --requirepass "$REDISPASS" --dir "$RUNDIR" --save '' --appendonly no > "$RUNDIR/redis.log" 2>&1 & rd=$!
for i in {1..60}; do pg_isready -U grip -h 127.0.0.1 -p "$PG_PORT" >/dev/null && break; sleep .25; done
createdb -h 127.0.0.1 -p "$PG_PORT" -U grip grip_test
export DATABASE_URL="postgresql://grip:$PGPASSWORD@127.0.0.1:$PG_PORT/grip_test" REDIS_URL="redis://:$REDISPASS@127.0.0.1:$REDIS_PORT/0" BIND_ADDR="127.0.0.1:$API_PORT" COOKIE_SECURE=false PUBLIC_ORIGIN="http://127.0.0.1:$WEB_PORT" GRIP_SANDBOX_TENDER="${GRIP_SANDBOX_TENDER:-false}"
export ADMIN_TOKEN="$(openssl rand -hex 32)" ADMIN_SUPPORT_TOKEN="$(openssl rand -hex 32)" STAFF_BOOTSTRAP_DISABLED=false
export GRIP_TEST_EMAIL=integration@example.test GRIP_TEST_PASSWORD="$(openssl rand -hex 20)" GRIP_TEST_API="http://127.0.0.1:$API_PORT/api/v1" GRIP_PROVISION_BIN="$BIN/grip-provision"
export GRIP_API_PROXY_TARGET="http://127.0.0.1:$API_PORT" GRIP_TEST_PORT="$WEB_PORT" GRIP_TEST_WEB="http://127.0.0.1:$WEB_PORT" GRIP_URL="http://127.0.0.1:$WEB_PORT/"
printf '%s' "$GRIP_TEST_PASSWORD" | "$GRIP_PROVISION_BIN" "$GRIP_TEST_EMAIL" "Synthetic Test Account" > "$RUNDIR/provision.log"
"$BIN/grip-api" > "$RUNDIR/api.log" 2>&1 & api=$!
for i in {1..80};do curl --noproxy '*' -fsS "$GRIP_API_PROXY_TARGET/readyz" >/dev/null 2>&1 && break;sleep .25;done
curl --noproxy '*' -fsS "$GRIP_API_PROXY_TARGET/readyz" >/dev/null
echo "Developer synthetic API ready"
cd "$ROOT/backend"
# The first phase runs the exact pre-migration binary against this disposable DB.
export QA_UPGRADE_STATE="$RUNDIR/email-upgrade.json"
QA_UPGRADE_PHASE=r21 python3 tests/order_email_snapshot_upgrade.py
kill "$api";wait "$api" || true;api=''
NEWBIN="${GRIP_UPGRADE_BIN:?required synchronized R22 binary directory}"
"$NEWBIN/grip-api" > "$RUNDIR/api-r22.log" 2>&1 & api=$!
for i in {1..80};do curl --noproxy '*' -fsS "$GRIP_API_PROXY_TARGET/readyz" >/dev/null 2>&1 && break;sleep .25;done
curl --noproxy '*' -fsS "$GRIP_API_PROXY_TARGET/readyz" >/dev/null
QA_UPGRADE_PHASE=r22 python3 tests/order_email_snapshot_upgrade.py
# Developer-only schema invariant, same isolated synthetic DB. An UPDATE must
# not retrofit any historical absent contact or alter captured buyer contact.
python3 - <<'PY'
import os,subprocess
from urllib.parse import urlsplit
db=urlsplit(os.environ['DATABASE_URL'])
assert db.hostname=='127.0.0.1' and db.path=='/grip_test'
base=['psql','-h',db.hostname,'-p',str(db.port),'-U','grip','-d','grip_test','-v','ON_ERROR_STOP=1','-tA','-c']
for where in ["customer_email IS NULL","customer_email='QA+Case@example.test'"]:
 check=subprocess.run(base+["UPDATE orders SET customer_email='forbidden@example.test' WHERE "+where],capture_output=True,text=True)
 assert check.returncode!=0 and 'Order customer email is immutable' in check.stderr
actual=subprocess.check_output(base+["SELECT count(*) FROM orders WHERE customer_email IS NULL OR customer_email='QA+Case@example.test'"],text=True)
assert actual.strip()=='3'
print('PASS schema-level immutable email guard on captured and historical null contacts')
PY
