# Commerce QA round 1 remediation (release 5 candidate)
**Developer regression: PASS** on Rust/Axum + PostgreSQL 17 + Redis, live Chromium 390 and 1440 using disposable synthetic fixtures. Independent release 5 black-box QA must still retest the integrated release. Release 4 evidence was not overwritten.

| Release 4 finding | Repair | Actual verification |
|---|---|---|
| HIGH assembly unqualified boolean | Explicit backend-eligible product + variant + quantity associations, checked against purchased lines and same-day service; per-unit fee, consent, canonical historical assembly snapshot; duplicate, foreign, excessive, ineligible selections rejected. Reschedule and split guard affected group until service is replanned. | API suite passed, Chromium selected Natural quantity 1 while Dark unselected. |
| MED payment summary stale fees | Quote obtained before moving from buyer to Payment; selection and address changes invalidate it; exact quoted shipping and assembly total shown on both mobile and desktop; quote required, revalidated by existing backend on placement. | Chromium displays subtotal 9,570,000, discount −957,000, delivery 80,000, assembly 150,000, total 8,843,000 on both Payment and review. |
| MED pickup wrongly requires address | Pickup suppresses irrelevant delivery address and recipient inputs; server accepts omitted/blank delivery address, stores blank for pickup, canonical venue/collector from quote; review and Order detail show them. | API and both viewport paths passed HN pickup with QA Alternate, empty address. |
| HIGH stale cart subtotal/coupon | Clear cached promotion snapshot synchronously on cart/coupon mutations, re-evaluate across cart/buyer routes, reject asynchronously stale response by fingerprint, avoid displaying stale monetary values. | Chromium actual 10% coupon 638,000 → 957,000 when natural quantity changes 1→2 alongside dark, direct checkout subtotal 6,380,000→9,570,000; actual order placed from current quote. |

## Test evidence
- `backend/tests/checkout_repair5.py` PASS against synchronized qa1-bin-v2; per-line assembly fee/snapshot, invalid selections, blocked incompatible reschedule, pickup venue/collector/address projection.
- `frontend/tests/commerce/repair5_browser.py` PASS at both 1440 and 390, real synthetic customer orders and promotion. Browser JS errors: none. Final mobile overflow assertion passed.
- 6 Commerce Node tests PASS, original mock Chromium flow both widths PASS.
- Svelte checker 0 errors / 0 warnings.
- Accessibility: 11 Commerce routes × 2 widths PASS, one native main + visible h1 each; App owns landmark.
- Backend worker owns merged synchronized candidate; older cached binary initially lacked new field and was rejected, v2 actual API proof above.
- Screenshots: `docs/evidence/commerce/repair5/`; full 12 screenshots in QA workspace `commerce/repair5/`. Synthetic data only.
- Reproduce using the isolated QA fixture, local live Vite proxy, `GRIP_TEST_API` and `GRIP_URL`, `ADMIN_TOKEN` synthetic staff token supplied via environment. Never execute against production.

## Remaining explicit boundaries
Assembly currently supports a separate service commitment on the same configured delivery date; independent service-provider appointment/capacity and replanning are not implemented. Group affected by assembly cannot be split/rescheduled independently. Eligibility seeds and fees/venue names are development configuration, not claimed production policies. Region is chosen explicitly; no address-geocoding provider. Payment remains COD (or explicitly enabled non-charge QA sandbox). Exact Figma visual parity still not claimed.
