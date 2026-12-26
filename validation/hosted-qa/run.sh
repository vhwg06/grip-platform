#!/bin/bash
set -euo pipefail
CANDIDATE=acf89a0fc854db565cd49e562d9ab06cfadf5f53
QA_REF=b11c00bcb7662ceec300c447bddd4ad5a08fe2ae
QA_PATH=qa-evidence/release6/visual/transitions.py
W="$GITHUB_WORKSPACE"
V="$W/validation-source/validation/hosted-qa"
PY="$(command -v python)"
RT="$RUNNER_TEMP/grip-private-runtime"
ART="$RUNNER_TEMP/grip-hosted-artifacts"
OUT=/workspace/shared/grip-qa-results/visual-r3
QAH=/home/gripqa
WEB=http://127.0.0.1:5180
API=http://127.0.0.1:18080/api/v1
PG="grip-qa-pg-$GITHUB_RUN_ID"
RD="grip-qa-redis-$GITHUB_RUN_ID"
mkdir -p "$RT/bin" "$RT/web" "$ART"
chmod 700 "$RT"
cp "$W/candidate/backend/target/debug/grip-api" "$W/candidate/backend/target/debug/grip-provision" "$RT/bin/"
cp -a "$W/candidate/frontend/dist/." "$RT/web/"
cp "$W/candidate/scripts/qa-proxy.py" "$RT/"
test "$(git -C "$W/candidate" rev-parse HEAD)" = "$CANDIDATE"
test "$(git -C "$W/qa-evidence-source" rev-parse HEAD)" = "$QA_REF"
{
 printf 'candidate=%s\nqa_evidence_commit=%s\nqa_script=%s\n' "$CANDIDATE" "$QA_REF" "$QA_PATH"
 git -C "$W/qa-evidence-source" hash-object "$W/qa-evidence-source/$QA_PATH"
 sha256sum "$RT/bin/grip-api" "$RT/bin/grip-provision" "$W/qa-evidence-source/$QA_PATH"
 printf 'frontend_tree_sha256='
 (cd "$RT"; find web -type f -print0 | sort -z | xargs -0 sha256sum | sha256sum | cut -d' ' -f1)
} > "$ART/BUILD-ID.txt"
# QA scripts run as a separate unprivileged user, unable to read source/runner
# private files or docker socket, and receive only synthetic role credentials.
id gripqa >/dev/null 2>&1 || sudo useradd --create-home --shell /usr/sbin/nologin gripqa
sudo mkdir -p "$OUT" "$QAH/input" "$QAH/tmp"
sudo chown gripqa:gripqa "$OUT" "$QAH/input" "$QAH/tmp"
sudo chmod 700 "$OUT" "$QAH/input" "$QAH/tmp"
sudo install -o gripqa -g gripqa -m 500 "$W/qa-evidence-source/$QA_PATH" "$QAH/input/independent.py"
sudo install -o gripqa -g gripqa -m 500 "$V/qa_exec.py" "$QAH/input/qa_exec.py"
chmod 700 "$W/candidate" "$W/qa-evidence-source" "$W/validation-source"
export PLAYWRIGHT_BROWSERS_PATH=/tmp/gripqa-browsers
CHROMIUM="$("$PY" - <<'PY'
from playwright.sync_api import sync_playwright
with sync_playwright() as p: print(p.chromium.executable_path)
PY
)"
test -x "$CHROMIUM"
chmod a+rx /tmp/gripqa-browsers
api='' proxy=''
cleanup() {
 for p in "$proxy" "$api"; do if [ -n "$p" ]; then kill "$p" 2>/dev/null || true; fi; done
 docker rm -f "$RD" "$PG" >/dev/null 2>&1 || true
}
trap cleanup EXIT
DBPASS="$(openssl rand -hex 24)"
CACHEPASS="$(openssl rand -hex 24)"
ADMIN_TOKEN="$(openssl rand -hex 32)"
ADMIN_SUPPORT_TOKEN="$(openssl rand -hex 32)"
CUSTOMER_PASSWORD="$(openssl rand -hex 20)"
OTHER_PASSWORD="$(openssl rand -hex 20)"
STAFF_PASSWORD="$(openssl rand -hex 20)"
SUPPORT_PASSWORD="$(openssl rand -hex 20)"
for secret in "$DBPASS" "$CACHEPASS" "$ADMIN_TOKEN" "$ADMIN_SUPPORT_TOKEN" "$CUSTOMER_PASSWORD" "$OTHER_PASSWORD" "$STAFF_PASSWORD" "$SUPPORT_PASSWORD"; do
 echo "::add-mask::$secret"
done
export ADMIN_TOKEN ADMIN_SUPPORT_TOKEN
export QA_STAFF_EMAIL=qa-admin@example.test QA_SUPPORT_EMAIL=qa-support@example.test
export QA_STAFF_PASSWORD="$STAFF_PASSWORD" QA_SUPPORT_PASSWORD="$SUPPORT_PASSWORD"
docker run --rm -d --name "$PG" -p 127.0.0.1:15432:5432 -e POSTGRES_DB=grip_test -e POSTGRES_USER=grip -e POSTGRES_PASSWORD="$DBPASS" postgres:17-alpine > "$RT/pg-id"
docker run --rm -d --name "$RD" -p 127.0.0.1:16379:6379 redis:8-alpine redis-server --requirepass "$CACHEPASS" --save '' --appendonly no > "$RT/redis-id"
for i in $(seq 1 60); do docker exec "$PG" pg_isready -U grip -d grip_test >/dev/null 2>&1 && break; sleep 1; done
docker exec "$PG" pg_isready -U grip -d grip_test >/dev/null
export DATABASE_URL="postgresql://grip:$DBPASS@127.0.0.1:15432/grip_test"
export REDIS_URL="redis://:$CACHEPASS@127.0.0.1:16379/0"
export BIND_ADDR=127.0.0.1:18080 COOKIE_SECURE=false PUBLIC_ORIGIN="$WEB" GRIP_SANDBOX_TENDER=true STAFF_BOOTSTRAP_DISABLED=false
printf '%s' "$CUSTOMER_PASSWORD" | "$RT/bin/grip-provision" qa-customer@example.test "QA Customer" > "$RT/provision.log"
printf '%s' "$OTHER_PASSWORD" | "$RT/bin/grip-provision" qa-other@example.test "QA Other Customer" >> "$RT/provision.log"
"$RT/bin/grip-api" > "$RT/api.log" 2>&1 & api=$!
for i in $(seq 1 60); do curl --noproxy '*' -fsS http://127.0.0.1:18080/readyz >/dev/null 2>&1 && break; sleep 1; done
curl --noproxy '*' -fsS http://127.0.0.1:18080/readyz > "$ART/readiness.json"
"$PY" - <<'PY'
import json,os,urllib.request,http.cookiejar
c=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
base='http://127.0.0.1:18080/api/v1'
def post(path,data,code):
    with c.open(urllib.request.Request(base+path,data=json.dumps(data).encode(),headers={'Content-Type':'application/json'},method='POST')) as r: assert r.status==code
post('/admin/session',{'token':os.environ['ADMIN_TOKEN']},204)
for role,label in [('admin','STAFF'),('support','SUPPORT')]:
    post('/admin/staff-principals',{'email':os.environ['QA_'+label+'_EMAIL'],'password':os.environ['QA_'+label+'_PASSWORD'],'display_name':'QA '+role,'role':role},201)
PY
"$PY" "$RT/qa-proxy.py" "$RT/web" 18080 5180 > "$RT/proxy.log" 2>&1 & proxy=$!
for i in $(seq 1 40); do curl --noproxy '*' -fsS "$WEB/readyz" >/dev/null 2>&1 && break; sleep .5; done
curl --noproxy '*' -fsS "$WEB/readyz" >/dev/null
# The runner's product source and all private credentials stay outside QA.
set +e
sudo -u gripqa env -i HOME="$QAH" PATH=/usr/local/bin:/usr/bin:/bin LANG=C.UTF-8 TMPDIR="$QAH/tmp" \
  CHROMIUM="$CHROMIUM" QA_WEB_URL="$WEB" QA_API_URL="$WEB/api/v1" \
  QA_CUSTOMER_EMAIL=qa-customer@example.test QA_CUSTOMER_PASSWORD="$CUSTOMER_PASSWORD" \
  QA_OTHER_EMAIL=qa-other@example.test QA_OTHER_PASSWORD="$OTHER_PASSWORD" \
  QA_STAFF_EMAIL="$QA_STAFF_EMAIL" QA_STAFF_PASSWORD="$STAFF_PASSWORD" \
  QA_SUPPORT_EMAIL="$QA_SUPPORT_EMAIL" QA_SUPPORT_PASSWORD="$SUPPORT_PASSWORD" \
  "$PY" "$QAH/input/qa_exec.py" "$QAH/input/independent.py" "$OUT"
rc=$?
set -e
# Explicit allowlist only; never publish private logs, process environments,
# browser profile, database, raw login screenshots, or temporary files.
for f in smoke.json public-smoke.png transitions.json runner-result.json qa-stdout.txt; do
 if sudo test -f "$OUT/$f" && ! sudo test -L "$OUT/$f"; then
  sudo cp -- "$OUT/$f" "$ART/$f"
  sudo chown "$(id -u):$(id -g)" "$ART/$f"
  chmod 600 "$ART/$f"
 fi
done
(cd "$ART"; find . -maxdepth 1 -type f ! -name MANIFEST.sha256 -print0 | sort -z | xargs -0 sha256sum > MANIFEST.sha256)
if [ -f "$ART/runner-result.json" ]; then cat "$ART/runner-result.json"; fi
exit "$rc"
