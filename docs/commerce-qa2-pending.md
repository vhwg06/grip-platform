# SF-04 follow-up: Cart pending-operation UX

Developer regression **PASS** against disposable live Rust API / PostgreSQL / Redis, using the actual storefront manager (dependency: `repair/qa2-storefront`) and Commerce Cart/Checkout.

- Explicit pending request displays immutable product name, configuration and requested quantity. No optimistic cart item, total or header count.
- Failure displays backend/transport message and actions **Thử lại**, **Bỏ yêu cầu**, and a route back to the product.
- All unresolved requests block checkout, including direct navigation to buyer/payment/review. Existing confirmed cart contents and totals stay unchanged until validation actually succeeds. Retry uses the original exact selection; dismissal explicitly drops only the failed request.
- On actual successful validation the committed item appears in the cart; retry cannot duplicate the accepted SKU quantity. Checkout re-enables only after resolution.

## Evidence

`frontend/tests/commerce/pending_cart_browser.py` PASS all six actual local API cases:
- 390 and 1440 × delayed success: existing Natural qty 1 persists, pending Dark qty 2 appears only after validation.
- 390 and 1440 × transport failure then retry: no mutation on failure; retry commits exactly Dark qty 2 once.
- 390 and 1440 × transport failure then discard: confirmed Natural qty 1 unchanged; checkout re-enables.
- In every case, direct `#/checkout` is blocked until pending/failure resolves; afterward normal buyer form and Cart continue action become available.
- No browser JS errors, no horizontal overflow. Svelte checker 0 errors / 0 warnings.

Tests control only the timing/failure of the first resolver transport; successful requests are sent to the real API. Run against a disposable local Vite/API fixture with `GRIP_URL` and local Chromium; never a production data source. Selected synthetic screenshots under `docs/evidence/commerce/qa2-pending`. Separate frozen release5 QA evidence unchanged. Independent integrated QA must retest the final merged candidate.
