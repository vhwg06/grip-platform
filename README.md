# GRIP platform

Development implementation of GRIP furniture storefront and staff console: lightweight Svelte 5/TypeScript/Vite frontend, Rust/Axum API, PostgreSQL 17 and Redis 8. The upstream SRS is copied verbatim under [docs/srs](docs/srs). See [acceptance status](docs/ACCEPTANCE.md) for requirement and visual evidence, known gaps and outstanding verification. This is a development candidate, not a certified production release.

## Catalog & product data guide

For product owners, catalog operators, designers and engineers: [GRIP Catalog & Product — Sổ tay mô hình hàng hóa và thiết kế dữ liệu](docs/catalog-product-data-guide.md) explains the implemented schema, property scopes, SKU/Pack semantics, admin workflow, storefront mapping, current API contracts and design-to-catalog examples.

## Run locally

Requires Docker Engine and Compose. From this repository:
```sh
./scripts/init-env.sh
docker compose up --build -d
docker compose ps
```

Open http://localhost:4173 (live API mode, same-origin reverse proxy). Health: http://localhost:4173/readyz. PostgreSQL and Redis stay on the internal Docker network. The script generates an untracked .env with unique random development credentials. The initial catalog fixture includes Mộc, Noma and Cella with variant identities and integer VND prices.

Create a synthetic customer with an operator-only command (Bash):
```sh
read -rsp 'Fixture password, 12+ characters: ' GRIP_PASS; echo
printf '%s' "$GRIP_PASS" | docker compose exec -T api grip-provision demo@example.test 'Demo User'
unset GRIP_PASS
```

For staff, select admin sign-in, choose bootstrap token, and use the local ADMIN_TOKEN from the private .env. Create a named admin and staff as needed, then disable bootstrap token login with STAFF_BOOTSTRAP_DISABLED=true and restart the API. Do not enter real customer/payment data into development fixtures. COD is available by default; GRIP_SANDBOX_TENDER=true enables explicit test-only authorization/decline, never a real charge.

## Verify

For exact candidate checkout, pinned developer tool versions, and reproducible compile/unit checks, see [developer workflow](docs/DEVELOPER-WORKFLOW.md).

- `cd frontend && npm ci && npm run check && npm test && VITE_API_MODE=live VITE_API_BASE_URL=/api/v1 npm run build`
- `cd backend && cargo test --locked --all-targets && cargo build --locked --bins`
- GitHub Actions runs Rust, frontend, HTTP, database upgrade and browser tests on every push and pull request. The integration jobs use disposable PostgreSQL and Redis fixtures.
- New frontend unit tests use the `*.test.*` convention under `frontend/src` or `frontend/tests`. Place HTTP suites under `backend/tests`, register the baseline revision and phases for each `*_upgrade.py` suite in `scripts/ci-upgrade-suites.sh`, and place Playwright specs under `qa/ui-pilot/tests`. Standalone browser scripts under `frontend/tests` are discovered by `scripts/ci-browser-suites.sh`.

Docker Compose is intended for local development. Production requires TLS, audited operator access/provisioning, an actual payment and logistics integration if business needs it, reliable backups, operational monitoring and deployment verification. Never publish the .env file or customer data.
