# R10 storefront Pack drift scoped developer verification

Base frozen release9 f3d56fe12b33ee1894b72a0c5526f2099f9f7a05. Test on combined R10 repair overlay and synchronized real PostgreSQL, Redis and Rust API, using local disposable fixture only. Not independent release QA or Figma parity certification.

- Svelte typecheck: 0 errors and 0 warnings.
- `frontend/tests/storefront-pack-drift.cjs`: exit 0, 12/12 stale PDP combinations and 12/12 fresh single-SKU card combinations (fixed reference and Pack dimension × 390/1440 × rename-only, quantity-only, combined).
- Real staff revision-controlled edits; public detail and resolve agree on current stable reference ID and composition, unchanged SKU. Old PDP intent fails without cart mutation; explicit refresh preserves same exact SKU and order quantity=2, updates visible label, base/selling unit and composition; a separate Add click is required. Cart retains canonical packDetails, qty2 ×120000=240000; normal real checkout quote returns the same authoritative Pack and totals. Fresh card direct Add writes exactly one selling unit and canonical metadata. No browser page errors during PDP checks.
- Saved-cart changes and B2B history/reconfirmation belong to AccountBiz/Commerce/backend; not covered by this test. Independent release QA still required.
