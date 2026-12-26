# Catalog Public · storefront

**Run.** Start the Svelte/Vite client with the repository's normal frontend commands. Default fixture mode exercises the three Figma examples. With the Rust/PostgreSQL/Redis stack running, set `VITE_API_MODE=live`; `VITE_API_BASE_URL` is the REST prefix (default `/api/v1`), **not** an origin to which a prefix is appended. Live requests never substitute demo products, ratings or stock on failure. The desktop and mobile layouts are part of one route, not separate apps.

**Try it.** `#/catalog` starts at Ghế băng; use the price filter, search at `#/search?q=noma` or open `#/products/noma`. Fixture mode exposes finish, seat size and pack; pick 4 chiếc and quantity 2: the cart receives two units of that four-piece SKU, not eight units. Live mode renders dimensions actually in the catalog (the starter database supplies finish only); no invented size, pack, image, rating or ETA is added to make the demo look fuller.

**Data boundaries.** Catalog lists models, with the explicit default SKU price. Axum exposes:
- `GET /catalog/products`: stable pagination, category/material/price/search/sort; models, not SKUs.
- `GET /catalog/products/:slug`: ordered media, information rows, exact sale-ready variants/dimensions and recommendations. `GET /catalog/products/:slug/recommendations` returns shopper-safe related models and reasons.
- `POST /catalog/products/:slug/resolve`: complete semantic selection only; equivalent normalized lengths resolve to the same SKU, ambiguous or incompatible matches do not silently resolve.
- `POST /cart/eligibility`: separate, anonymous SKU/desired-quantity advisory, not a reservation and not a Catalog projection. No raw stock, warehouse data or order records. Checkout validates again at sale.
- Promotions owns effective prices and eligibility windows, Engagement owns published reviews, and Checkout owns delivery/pickup options. This storefront consumes their read APIs. It does not infer campaigns, order discounts or delivery from arbitrary display properties.

**Verification.** [Per-requirement and per-frame matrix](coverage-storefront.md), [machine-readable Figma inventory](storefront-coverage.json), and [private QA evidence](evidence/storefront/) distinguish browser/HTTP passes from visually blocked states. No 100% visual certification: the original mobile Browse artwork and eight vertical anchors are checked; the remaining frames lack individual reference exports. User-facing seed totals intentionally show three, not 42. No Figma file was edited.
