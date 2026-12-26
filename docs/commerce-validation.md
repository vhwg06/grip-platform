# Commerce implementation / verification
- **Frontend:** Cart/Checkout (promo quote, variant-safe lines, purchase eligibility, owned quote, COD only, immutable B2B source, save for later), Orders (session-owned detail/history, verified guest lookup, current fulfillment group/slot/change history, historical confirmation document), Aftersales (line-specific partial returns and support intent cases).
- **Backend:** 0200 quote/slot capacity + canonical checkout snapshots; 0201 fulfillment allocations/history/support cases. Core order transaction owns stock/idempotency and consumes quote plus applied promotions atomically.
- **Passed:** Six Node commerce tests, Svelte checker zero errors, earlier Chromium mock desktop 1440/mobile 390; real Postgres/Redis `backend/tests/commerce_extra_acceptance.py` passed private/guest access and idempotency, immutable receipt/reschedule version conflict, split group independent transitions and cancellation gate, support case state and partial return caps. The smoke executed against temporary synthetic data.
- **Live browser test:** `frontend/tests/commerce/live_browser_flow.py` passed desktop 1440 and mobile 390 against the frozen release1 Rust+PG+Redis build. Actual checkout/price quote/COD placement, group view/reschedule, historical receipt download, active-delivery missing-item gate, contact-verified guest lookup, cancellation, specialized damaged-item case, and two partial returns until exhausted all passed, with no JS errors or horizontal overflow. Later lookup hardening adds per-reference rate limiting and minimized group projection; pending final integrated build+test.
- **Coverage status:** Figma CSV enumerates the 182 named state/viewport frames of Checkout, Order and Aftersales, including operator frames assigned to admin. Exact screen fidelity is not verified: design-context/render quota reached. SRS CSV maps 299 headings/patch requirements; "verified" means a targeted behavioral contract tested, not whole-module completeness.
- **Open external/commercial contracts:** production payment-provider authorization/refunds, gift/reward tender/settlement; tax invoice provider; carrier tracking and warranty/parts coverage are not fabricated. Current provider-independent support cases and COD are real backend workflows, not those unavailable external integrations. Show-more currently client-side. Production delivery regions, schedule capacity and fee rules need real business configuration; development seeds do not assert the user's policy.

## Reproduce against a disposable QA environment
These commands are only for a fresh synthetic local database. The end-to-end scripts place/cancel synthetic orders, submit return/support cases and operate with a synthetic staff token. Never run the fixtures on production or a customer's existing database.

1. Start local Rust API with an empty PostgreSQL/Redis test instance and the repository migrations/seed fixtures (see `backend/README.md`). Use a fresh stack or isolated test database and Redis instance. Set `PUBLIC_ORIGIN=http://127.0.0.1:5184` for local Vite browser tests; set local synthetic `ADMIN_TOKEN` in the process environment, never in frontend code.
2. Backend test: from `backend/`, with the synthetic staff token inherited by the shell:
   ```sh
   GRIP_TEST_API=http://127.0.0.1:8080/api/v1 python3 tests/commerce_extra_acceptance.py
   ```
3. Frontend static/type/unit tests:
   ```sh
   cd frontend
   npm ci
   npm run check
   node --test src/features/commerce/*.test.mjs
   ```
4. Start local Vite against the isolated API; in another terminal run Python Playwright with a local Chromium executable (or install Playwright browser in QA). Set `GRIP_URL=http://127.0.0.1:5184`; optionally `CHROMIUM=/path/to/chromium`.
   ```sh
   VITE_API_MODE=live GRIP_API_PROXY_TARGET=http://127.0.0.1:8080 npm run dev -- --port 5184
   # Separate terminal, cwd frontend/, same synthetic ADMIN_TOKEN
   GRIP_URL=http://127.0.0.1:5184 python3 tests/commerce/live_browser_flow.py
   ```
   For the browser mock suite, restart Vite with `VITE_API_MODE=mock` and run `tests/commerce/browser_flow.py`. Mock mode does not create real orders.
5. Optional non-charge payment QA: rebuild/restart the test API with `GRIP_SANDBOX_TENDER=true`, start the live frontend above, and run `tests/commerce/sandbox_tender_browser.py`. Production leaves this flag false. Sandbox approval/decline never accepts card details or makes network payment requests.
