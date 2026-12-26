# GRIP API

Axum + PostgreSQL + Redis. Prices use signed integer VND; timestamps use UTC.
PostgreSQL is authoritative. Redis stores expiring sessions and rate limits; the legacy catalog projection has a short, invalidated read-through cache. Redis failure does not authenticate anyone.

## Development with Docker Compose

From repository root run `./scripts/init-env.sh`, then `docker compose up --build -d`. The full-stack web entry is http://localhost:4173. The API is reverse-proxied at `/api/v1`. Database and cache are internal-only. Check `docker compose ps` and `docker compose logs api`; do not paste secrets into issue reports. The Compose website is compiled in live API mode rather than mock mode.

There are no default customer passwords or public registration. To create a local fixture account in Bash:
```sh
read -rsp 'Fixture password (12+ characters): ' GRIP_PASS; echo
printf '%s' "$GRIP_PASS" | docker compose exec -T api grip-provision demo@example.test 'Demo User'
unset GRIP_PASS
```
Staff sign-in supports individual operator email/password accounts; the random admin bootstrap token in the private .env provisions the first named administrator. Use the Staff Access panel to create operators; support has read-only customer-directory access. Set STAFF_BOOTSTRAP_DISABLED=true after setup and restart the API to disable shared credential sign-in. No secret appears in frontend code. Use TLS, secure cookies, explicit allowed origins, managed secrets, backups and individual operator credentials before public deployment. No external payments, shipments, invoices, emails or purchases are issued by the development stack.

## Native development

Start PostgreSQL 17 and Redis on private interfaces. Export `DATABASE_URL`, `REDIS_URL`, a unique 32+ character `ADMIN_TOKEN`, and for local HTTP only `COOKIE_SECURE=false`. Optionally configure a distinct `ADMIN_SUPPORT_TOKEN`. Run `cargo run --locked --bin grip-api` from this directory. Default listen address: 127.0.0.1:8080. Embedded sqlx migrations run automatically on startup. Checks: `GET /healthz` (liveness), `GET /readyz` (both data services).

## Requests and boundaries

All routes are under `/api/v1` unless specified. Staff routes require their own HttpOnly session. Customer routes use a separate anonymous/account cookie; private records are owner- or active-business-scoped. Business quotations/handoffs do not create orders or reserve inventory. A placed order records the accepted prices, variant/SKU, configuration, promotion and fulfillment snapshots.

- Browse `GET /catalog/products` and `GET /catalog/products/{slug}`; legacy `/products` endpoints expose availability but not raw quantities.
- Request a cookie with a customer API call. Sign in with `POST /auth/login`; profile, addresses, engagement and memberships have dedicated owner-scoped APIs.
- Select `GET /checkout/options?zone=HCM`, then `POST /checkout/quote` with exact variant IDs, quantities, chosen service and slot. Quote is short-lived. Submit the same selections and quote ID to `POST /orders` with an `Idempotency-Key` header. COD is the default. Explicitly opt in with GRIP_SANDBOX_TENDER=true for non-charge QA approval/decline flows; these use no real card details and do not communicate with a payment processor.
- Factual order state and fulfillment action eligibility come from the server; quantities within individual order lines govern returns. Coupons, redemption and order placement are transactional.
- Staff authentication: `POST /admin/session`, `{"token":"…"}`. Never embed credentials in frontend assets. See `src/main.rs` and domain routers for the exact method/path inventory.
- No standards-compliance or pixel-perfect certification is implied by the passing tests. Product/SRS traceability and outstanding gaps live under docs.

## Verification

`cargo test --locked --all-targets` and `cargo build --locked --bins`. For real HTTP acceptance use a disposable database/cache and synthetic test credentials. `tests/acceptance.py` exercises auth, ownership, product projections, B2B request → quote → handoff, variant-specific checkout, idempotent placement, order state gates and partial returns. `tests/content_acceptance.py` covers separately versioned draft/public content lifecycles. Do not run destructive fixture tests against a production API.
