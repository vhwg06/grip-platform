# GRIP frontend

Svelte 5, TypeScript and Vite. Lightweight client-side application with lazy feature bundles, shared controls and design tokens. No component framework or global CSS library. Original asset files included only when retrieved from the authorized Figma source.

## Run (Node 22.12+; Node 24 recommended)

```sh
npm ci
npm run dev
npm run check
npm test
npm run build
```

Default fixture mode demonstrates flows with synthetic data and **is not a live store**. Fixture state is local to the browser, not synchronized with the API. Use live mode to exercise persistent, validated workflows. In production the Compose setup builds the frontend with live mode enabled and serves API requests same-origin through nginx.

```sh
VITE_API_MODE=live VITE_API_BASE_URL=/api/v1 GRIP_API_PROXY_TARGET=http://127.0.0.1:8080 npm run dev
```

Use the root Compose instructions to start PostgreSQL, Redis and Axum first. The proxy preserves the inbound host so server origin checks function. Never put a password/token in VITE_* configuration.

## Routes

| Feature | Entry |
|---|---|
| Public catalog | `/#/catalog`, `/#/products/:slug`, `/#/collections`, `/#/search` |
| Shopping and aftersales | `/#/cart`, `/#/checkout`, `/#/orders`, `/#/aftersales` |
| Account and business | `/#/account`, `/#/account/saved`, `/#/business` |
| Editorial public | `/#/content`, `/#/guides`, `/#/content/:slug` |
| Staff | `/#/admin/products`, `/#/admin/promotions`, `/#/admin/orders`, `/#/admin/content` (other areas from staff navigation) |

## Quality and coverage

Browser and API acceptance tests use synthetic fixtures only, not customer records. See [global acceptance dashboard](../docs/ACCEPTANCE.md) for actual functional evidence and remaining SRS/Figma gaps. Figma metadata mapping is not full visual validation. Browser tests under tests/ include mock journeys and dedicated live tests; live tests require a disposable locally provisioned test database, Redis and API, with environment-provided test credentials.

For mock Content smoke, build and preview, then use Python Playwright with an installed Chromium:
```sh
npm run preview
python3 tests/smoke-content.py --base http://127.0.0.1:4173
```
