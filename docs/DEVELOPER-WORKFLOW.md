# Developer workflow

Use an isolated development checkout of one reviewed candidate. This workflow checks source compilation and developer unit tests; it does **not** certify product behavior, Figma parity or complete SRS coverage.

## Checkout the exact candidate

Use ordinary Git HTTPS and a fresh destination. For the latest integrated developer milestone, start from `main` and pin its independently verified full commit SHA. To verify a branch checkpoint instead, set the branch and its reviewed SHA together.

```sh
CANDIDATE_BRANCH=main
# Example of the verified Wave25 baseline; replace with today's verified main SHA.
CANDIDATE_SHA=274fb096e82606536b378b17e797565639e21351
git clone --depth 1 --single-branch --filter=blob:none --sparse --branch "$CANDIDATE_BRANCH" https://github.com/vhwg06/grip-platform.git grip-dev
cd grip-dev
# The Figma source is preserved in the repository; it is not needed for compile/unit checks.
git sparse-checkout set frontend backend scripts docs
test "$(git rev-parse HEAD)" = "$CANDIDATE_SHA"
git rev-parse HEAD 'HEAD^{tree}'
test -z "$(git status --porcelain)"
```

Stop if the expected SHA differs or tracked files are unexpectedly modified. Do not silently test a different candidate. Publish scoped changes to their own branch. Promote only peer-reviewed changes whose exact integrated candidate passes developer checks, using a normal non-force main update after verifying the expected current main SHA. Preserve the Figma subtree. A branch checkpoint alone is not a completed milestone.

## Frontend developer checks

Verified developer builds use Node 24.24.0 and npm 11.21.3; the project requires Node >=22.12.0. Install locked dependencies and verify in the frontend directory:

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

Use the official Rust toolchain ([rustup instructions](https://rust-lang.github.io/rustup/installation/index.html)). The verified compiler and Cargo version is 1.101.0. Install this version with the minimal profile in an authorized development environment; no system installation is needed.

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

Compile/unit counts must name the exact candidate and describe what actually ran. For example, main `274fb096e82606536b378b17e797565639e21351` verified Svelte 0 errors/0 warnings, 274 frontend unit tests, a live-mode production frontend build, and 42 Rust binary unit tests. These local compile/unit checks did not verify actual website UI/API behavior. Existing [GitHub Actions run #743](https://github.com/vhwg06/grip-platform/actions/runs/52842811862) separately reports successful PostgreSQL/Redis HTTP regression suites for that same SHA. CI results are commit- and scope-specific, not a substitute for independent end-to-end or visual acceptance on the running product.
