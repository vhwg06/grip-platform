# QA3 Storefront scoped verification

This is developer regression evidence from the recovered combined R7 development candidate, **not independent release acceptance or a Figma parity certification**. The frozen release6 QA runtime and reports were not modified.

- Base product commit: `acf89a0fc854db565cd49e562d9ab06cfadf5f53`.
- Storefront product-source head tested: `3a58e7ecec53616c32457d990b0c8e0dab51908f`.
- Account/commerce/admin/backend QA3 deltas were present in the shared verified R7 candidate. The integration owner verified the exact merged source manifest and rebuilt the actual Rust binaries.
- Date: 2026-12-26. Chromium 158.0.8127.0; real local Axum/PostgreSQL/Redis and Vite same-origin proxy, fresh disposable local fixture DB. No simulated success responses.

## SF04-A11Y-01: 6/6 scoped browser cases passed

`frontend/tests/storefront-pending-shell.cjs`, exit status 0, using actual resolved SKU MOC-DARK, quantity 2.

| Viewport | Destination clicked while resolver pending | Actual result |
|---|---|---|
| 390 | Về GRIP / content | Same stable role=status row changed to explicit committed success, DARK ×2, immediate badge |
| 390 | Tài khoản / account | Network failure retained; user retry committed DARK ×2 once; same live region announced success |
| 390 | GRIP logo / catalog | Same stable live-region success; exact DARK ×2 once |
| 1440 | Về GRIP / content | Same stable role=status row changed to explicit committed success, DARK ×2, immediate badge |
| 1440 | Tài khoản / account | Network failure retained; user retry committed DARK ×2 once; same live region announced success |
| 1440 | GRIP logo / catalog | Same stable live-region success; exact DARK ×2 once |

Assertions require same DOM node, one polite status region, `aria-atomic=true`, explicit “Đã thêm vào giỏ hàng.” text, original selection/quantity, actual cart commit and badge, no global duplicate Cart notice, and no stale success after leaving Cart.

## Prior SF04 navigation regression: 10/10 passed

`frontend/tests/storefront-pending-navigation.cjs`, exit status 0: both 390 and 1440, each normal Add; rapid real Add→Cart; held real resolver Add→Cart then PDP remount; forced network abort then retry; single-SKU card rapid navigation. Each was one actual accepted cart line at exact selected quantity, never a speculative write.

The test runner executed the two browser scripts together with exit status 0. Existing Svelte-check on combined R7 reported zero errors and zero warnings. G06 actual result is recorded separately below.

## G06 contextual guest Save restoration — 2/2 actual peer browser cases passed

The AccountBiz repair owner reported actual combined R7 `frontend/tests/accountbiz-qa3.py` success at 390 and 1440, rerun after an unrelated G23 timestamp-precision test repair. Guest selected MOC-DARK with quantity 2 and pressed Save, authenticated through the real login API, then returned to the exact PDP. Both cases asserted SKU MOC-DARK, selected Gỗ tối radio, quantity 2, saved button aria-pressed true, exactly one authenticated PUT, and exactly one saved Dark reference via the real API. Manual Natural selection stayed under shopper control; ordinary return defaulted Natural, proving one-shot context. This is observed peer developer evidence, not independent release acceptance.

## Earlier Storefront regressions and HTTP fixture compatibility

A separate fresh R7 fixture DB ran `frontend/tests/storefront-qa-repair.cjs`, exit status 0: SF-01/02/03 passed at 390 and 1440. VIS-01 measured section y1808, reason line 16px and two 342×112 rows at y1908/2036. No source-specific visual parity claim beyond those measured anchors.

The new durable ProductImage ownership FK correctly rejected a raw synthetic side-image INSERT in the older `backend/tests/catalog_public_acceptance.py`. The fixture now registers `('side','moc')` in `catalog_product_image_owner` before its media assignment, preserving every original public-query/variant fallback assertion and all product constraints. Fresh real R7 PostgreSQL/Redis HTTP rerun exited 0: deterministic paging, filters, safe DTO, stable slug, readiness, explicit default, ordered gallery, selected-image fallback, exact canonical resolution, active-only recommendations.
