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

The test runner executed the two browser scripts together with exit status 0. Existing Svelte-check on combined R7 reported zero errors and zero warnings. G06 contextual login restoration is a separate scenario tracked by AccountBiz's `frontend/tests/accountbiz-qa3.py`; await its actual integrated run rather than infer from static checks.
