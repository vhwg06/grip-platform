# Developer workflow

Use an isolated development checkout of one reviewed candidate. This workflow checks source compilation and developer unit tests; it does **not** certify product behavior, Figma parity or complete SRS coverage.

## Checkout the exact candidate

If the repository is accessible via ordinary Git HTTPS, use a fresh destination. Example: the verified wave-3 candidate. Replace both values together for later candidates.

```sh
CANDIDATE_BRANCH=repair/r35-paired-dev-wave3
CANDIDATE_SHA=adbb63ee90522d2d43cf3b6cfc16a8b2215165a2
git clone --depth 1 --single-branch --branch "$CANDIDATE_BRANCH" https://github.com/vhwg06/grip-platform.git grip-dev
cd grip-dev
test "$(git rev-parse HEAD)" = "$CANDIDATE_SHA"
git rev-parse HEAD 'HEAD^{tree}'
test -z "$(git status --porcelain)"
```

Stop if the expected SHA differs or tracked files are unexpectedly modified. Do not silently test a different candidate. Publish reviewed changes to their own branch; keep the accepted baseline and main unchanged.

## Frontend developer checks

The wave-3 verification used Node 24.24.0 and npm 11.21.3; the project requires Node >=22.12.0. Install locked dependencies and verify in the frontend directory:

```sh
cd frontend
npm ci --ignore-scripts --no-audit --no-fund
npm run check
npm test
VITE_API_MODE=live VITE_API_BASE_URL=/api/v1 npm run build
cd ..
```

Use `npm ci --offline` with the same flags when the lockfile's dependencies are already cached. The build generates `frontend/dist`; it does not start a site or connect to the API.

## Backend developer checks

Use the official Rust toolchain ([rustup instructions](https://rust-lang.github.io/rustup/installation/index.html)). The wave-3 compiler and Cargo version was 1.101.0. Install this version with the minimal profile in an authorized development environment; no system installation is needed.

```sh
rustup toolchain install 1.101.0 --profile minimal
cd backend
env -u DATABASE_URL -u REDIS_URL SQLX_OFFLINE=true cargo +1.101.0 check --locked --bins
env -u DATABASE_URL -u REDIS_URL SQLX_OFFLINE=true cargo +1.101.0 test --locked --offline --bins
cd ..
```

The locked check can fetch standard dependencies on first use; the offline test requires those dependencies to be cached. The binary unit tests use in-process synthetic values and are separate from HTTP acceptance tests. Never point developer tests at a production database, cache or external provider.

## Live local site (separate from compile/unit checks)

Actual live development requires PostgreSQL 17, Redis 8 and the API, all in a disposable local environment. Follow [local Compose setup](../README.md#run-locally) or the documented [native backend requirements](../backend/README.md#native-development). Keep the website on loopback, use only synthetic fixtures, and keep local configuration out of Git. Never run production or external-service operations for a developer smoke test. If the environment does not support starting a service, report the blocker rather than presenting mock responses as live.

Compile/unit counts must name the exact candidate and describe what actually ran. For example, wave-3 `adbb63ee90522d2d43cf3b6cfc16a8b2215165a2` verified Svelte 0 errors/0 warnings, 91 frontend unit tests, a live-mode production frontend build, and 33 Rust binary unit tests. This did not verify actual website UI/API behavior. Independent end-to-end or visual acceptance, if requested separately, must test the running product and report its own scope and evidence.
