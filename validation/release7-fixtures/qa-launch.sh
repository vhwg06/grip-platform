#!/bin/bash
# Developer-provided isolated runtime launcher. Test process sees UI/HTTP and
# synthetic roles only. Requires matching built bin/grip-api, bin/grip-provision
# and web/ under GRIP_QA_RUNTIME_ROOT, plus PostgreSQL/Redis binaries on PATH.
set -euo pipefail
PROFILE="${QA_FIXTURE_PROFILE:-split}"
case "$PROFILE" in split|capacity|members) ;; *) echo "Unknown QA fixture profile"; exit 2;; esac
export QA_FIXTURE_PROFILE="$PROFILE"
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="${GRIP_QA_RUNTIME_ROOT:-$HERE}"
ROOT="$(cd "$ROOT" && pwd)"
[ "$#" -gt 0 ] || { echo 'Usage: qa-launch.sh <QA-authored command> [args]'; exit 2; }
[ -x "$ROOT/bin/grip-api" ] && [ -f "$ROOT/web/index.html" ] || { echo "Frozen runtime not installed"; exit 1; }
CHILD_PATH="${GRIP_QA_CHILD_PATH:-$PATH}"
export PATH="${GRIP_QA_TOOL_PATH:-$PATH}"
if [ -n "${GRIP_QA_LIB_PATH:-}" ]; then export LD_LIBRARY_PATH="$GRIP_QA_LIB_PATH"; fi
PG_PORT="${QA_PG_PORT:-15432}"; REDIS_PORT="${QA_REDIS_PORT:-16379}"
API_PORT="${QA_API_PORT:-18080}"; WEB_PORT="${QA_WEB_PORT:-5180}"
WEB="http://127.0.0.1:$WEB_PORT"
OUT="${QA_WORKDIR:-$ROOT/qa-output}"; mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
RUNDIR=$(mktemp -d "$HERE/run-XXXXXX"); chmod 700 "$RUNDIR"
QATMP=$(mktemp -d "$OUT/temp-XXXXXX"); chmod 700 "$QATMP"
pg='';rd='';api='';proxy=''
cleanup(){
 for p in "$proxy" "$api" "$rd" "$pg"; do if [ -n "$p" ]; then kill "$p" 2>/dev/null || true; fi; done
 for p in "$proxy" "$api" "$rd" "$pg"; do if [ -n "$p" ]; then wait "$p" 2>/dev/null || true; fi; done
 # Only this invocation's generated private fixture cluster.
 python3 - "$RUNDIR" "$HERE" <<'PY_SAFE'
import pathlib,shutil,sys
run=pathlib.Path(sys.argv[1]).resolve();root=pathlib.Path(sys.argv[2]).resolve()
if run.parent==root and run.name.startswith('run-') and run.is_dir():shutil.rmtree(run)
PY_SAFE
}
trap cleanup EXIT
export PGPASSWORD="$(openssl rand -hex 24)"
printf '%s\n' "$PGPASSWORD" > "$RUNDIR/pgpass";chmod 600 "$RUNDIR/pgpass"
initdb -D "$RUNDIR/pg" --auth-local=trust --auth-host=scram-sha-256 --pwfile="$RUNDIR/pgpass" -U grip --encoding UTF8 --locale=C > "$RUNDIR/init.log"
postgres -D "$RUNDIR/pg" -c unix_socket_directories='' -c listen_addresses=127.0.0.1 -p "$PG_PORT" > "$RUNDIR/pg.log" 2>&1 & pg=$!
REDISPASS="$(openssl rand -hex 24)"
redis-server --bind 127.0.0.1 --port "$REDIS_PORT" --requirepass "$REDISPASS" --dir "$RUNDIR" --save '' --appendonly no > "$RUNDIR/redis.log" 2>&1 & rd=$!
for i in {1..40}; do pg_isready -U grip -h 127.0.0.1 -p "$PG_PORT" >/dev/null && break; sleep .25; done
createdb -h 127.0.0.1 -p "$PG_PORT" -U grip grip_test
export DATABASE_URL="postgresql://grip:$PGPASSWORD@127.0.0.1:$PG_PORT/grip_test" REDIS_URL="redis://:$REDISPASS@127.0.0.1:$REDIS_PORT/0" BIND_ADDR="127.0.0.1:$API_PORT" COOKIE_SECURE=false PUBLIC_ORIGIN="$WEB" GRIP_SANDBOX_TENDER=true
export ADMIN_TOKEN="$(openssl rand -hex 32)" ADMIN_SUPPORT_TOKEN="$(openssl rand -hex 32)" STAFF_BOOTSTRAP_DISABLED=false
CUSTOMER_EMAIL=qa-customer@example.test; CUSTOMER_PASSWORD="$(openssl rand -hex 20)"
OTHER_EMAIL=qa-other@example.test; OTHER_PASSWORD="$(openssl rand -hex 20)"
STAFF_EMAIL=qa-admin@example.test; STAFF_PASSWORD="$(openssl rand -hex 20)"
SUPPORT_EMAIL=qa-support@example.test; SUPPORT_PASSWORD="$(openssl rand -hex 20)"
printf '%s' "$CUSTOMER_PASSWORD" | "$ROOT/bin/grip-provision" "$CUSTOMER_EMAIL" "QA Customer" > "$RUNDIR/provision.log"
printf '%s' "$OTHER_PASSWORD" | "$ROOT/bin/grip-provision" "$OTHER_EMAIL" "QA Other Customer" >> "$RUNDIR/provision.log"
THIRD_EMAIL=qa-third@example.test; THIRD_PASSWORD="$(openssl rand -hex 20)"
printf '%s' "$THIRD_PASSWORD" | "$ROOT/bin/grip-provision" "$THIRD_EMAIL" "QA Third Customer" >> "$RUNDIR/provision.log"
# Existing synthetic operational service configuration, in newly generated grip_test only.
if [ "$PROFILE" = capacity ]; then
  psql -X -v ON_ERROR_STOP=1 -h 127.0.0.1 -p "$PG_PORT" -U grip -d grip_test -At -c "UPDATE fulfillment_services SET capacity=1 WHERE id='hcm-pickup' RETURNING id" | grep -qx hcm-pickup
fi
"$ROOT/bin/grip-api" > "$RUNDIR/api.log" 2>&1 & api=$!
for i in {1..40}; do curl --noproxy '*' -fsS "http://127.0.0.1:$API_PORT/readyz" >/dev/null 2>&1 && break;sleep .25;done
curl --noproxy '*' -fsS "http://127.0.0.1:$API_PORT/readyz" >/dev/null
export STAFF_EMAIL STAFF_PASSWORD SUPPORT_EMAIL SUPPORT_PASSWORD API_PORT
python3 - <<'PY'
import json,os,urllib.request,http.cookiejar
c=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
base='http://127.0.0.1:'+os.environ['API_PORT']+'/api/v1'
def post(path,data,code):
    with c.open(urllib.request.Request(base+path,data=json.dumps(data).encode(),headers={'Content-Type':'application/json'},method='POST')) as r:assert r.status==code
post('/admin/session',{'token':os.environ['ADMIN_TOKEN']},204)
for role,label in [('admin','STAFF'),('support','SUPPORT')]:
    post('/admin/staff-principals',{'email':os.environ[label+'_EMAIL'],'password':os.environ[label+'_PASSWORD'],'display_name':'QA '+role,'role':role},201)
PY
export CUSTOMER_EMAIL CUSTOMER_PASSWORD OTHER_EMAIL OTHER_PASSWORD THIRD_EMAIL THIRD_PASSWORD
python3 "$HERE/fixture-seed.py" > "$RUNDIR/fixture.json"
python3 "$ROOT/qa-proxy.py" "$ROOT/web" "$API_PORT" "$WEB_PORT" > "$RUNDIR/web.log" 2>&1 & proxy=$!
for i in {1..40}; do curl --noproxy '*' -fsS "$WEB/readyz" >/dev/null 2>&1 && break;sleep .25;done
curl --noproxy '*' -fsS "$WEB/readyz" >/dev/null
echo "Frozen GRIP QA ready: $WEB"
cd "$OUT"
env -i PATH="$CHILD_PATH" HOME="$HOME" LANG=C.UTF-8 TMPDIR="$QATMP"  QA_FIXTURE_PROFILE="$PROFILE" QA_FIXTURE_JSON="$(cat "$RUNDIR/fixture.json")" QA_THIRD_EMAIL="$THIRD_EMAIL" QA_THIRD_PASSWORD="$THIRD_PASSWORD" QA_WEB_URL="$WEB" QA_API_URL="$WEB/api/v1"  QA_CUSTOMER_EMAIL="$CUSTOMER_EMAIL" QA_CUSTOMER_PASSWORD="$CUSTOMER_PASSWORD"  QA_OTHER_EMAIL="$OTHER_EMAIL" QA_OTHER_PASSWORD="$OTHER_PASSWORD"  QA_STAFF_EMAIL="$STAFF_EMAIL" QA_STAFF_PASSWORD="$STAFF_PASSWORD"  QA_SUPPORT_EMAIL="$SUPPORT_EMAIL" QA_SUPPORT_PASSWORD="$SUPPORT_PASSWORD"  CHROMIUM="${CHROMIUM:-chromium}" "$@"
