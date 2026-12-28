# R17 integrated visual repair — developer verification

Frozen parent R16 `ded992fde9768f2d2f95fbea86906d7ed577a2f4`. Independent developer worker heads:
- account: `a00ee35dd72e7972a6c3b09edfd06c8d33f946a6` (8 scoped paths)
- engagement: `3366c7722800fb594a092089792e784575b51c5f` (14 scoped paths)
- catalog: `b8ad718c120f7dee2d73356f0528561e8224d38c` (14 scoped paths)
- checkout: `e09752ff5d02466421fb903a68863d567ecacbb1` (11 scoped paths)
- order: `6579a159165921a72c4db4673c89b704769b4d19` (9 scoped paths)
- admin: `9ecfe45939d6cde5ef4de5289d9d4cb4dad494e3` (8 scoped paths)
- content: `06f4bdb3e6f924235847f8567d3216b251160d8b` (2 scoped paths)

All 66 deltas are disjoint; 401 required local runtime/test/spec/delta blobs independently verified using Git SHA1, length, and mode; no source deletions. No backend changes: all 55 backend build inputs and both runtime binary bytes exactly R14/R16. Prior R14 Rust24/24 and isolated HTTP21/21 tests remain applicable to the same backend; not newly rerun for R17. Fresh integrated Svelte0 errors/0 warnings, FE51/51 units, live production build passed.

## Actual integrated checks (local disposable API/PG/Redis/Chromium)
- Account and public B2B: real authentication/context chooser, disabled inactive context, owner controls, real request origin, form, proposal/revision/decline/timeline on 390 & 1440. No order/handoff purchase.
- Catalog: actual exact dark SKU + qty2 contextual Save/auth return, listing query/sort/page2/exact card, cart preview/edit/remove/subtotal/escape/retry, detached navigation, delivery/pickup actual controls and related products on both widths. Engagement: production static contextual Save 4 states (PDP/listing × 390/1440), exact PUT and actual offline retry. Final saved hub complete journeys 390/1440 passed named list assignment, local read-only sharing/copy/revoke, card data preserved. Initial hub harness failed because immediate visibility check could skip sign-in CTA during render. Actual diagnostic confirmed dialog hidden→visible race and normal route. Final bounded strict dialog wait and exact SKU write test passed on final artifact, no product change for that correction.
- Cart/checkout: actual production static coupon valid/invalid/reprice/remove/continue and keyboard, buyer/delivery/payment/review and current context, SF04 6/6, assembly consent date change 2/2, B2B Pack composition drift/recovery/ack preview 2/2, both widths. Explicitly pre-placement; zero order submissions.
- Order/Aftersales: actual authenticated empty order/case list and read-only fetch pass390/1440; nonempty customer/staff detail, cancellation keep, reason gating, stale/rejected branch and schedule controls were only explicitly intercepted deterministic boundary fixtures (not real order/cancellation/return/refund/shipment). Both fixture widths passed on final static artifact. No actual nonempty order scenario claimed.
- Admin: actual final local synthetic Catalog create/edit/readiness/preview/publish/archive, guest visibility, retained identity, context menu; B2B queue/builder/role and private draft/save/edit/share/issue/decline, both widths, no order. Only local disposable publication and local request records, no production. Content guide-origin producer + actual public sign-in → contextual Business form and return both widths, no request/order. Final actual static CMS canonical category valid/guest navigation and invalid 422/private both widths.

No original Figma raster bytes, raw QA evidence denied by tools, credentials, or private live IDs were added. The source-observed visual targets and supported workflows are improved; unobserved states, fixture-only order details, deeper Admin editors and unavailable frame references are not certified. Independent black-box QA and full SRS/Figma acceptance remain separate.

Artifact SHA256:
- grip-api a0101bf8500459ad7e47524429cdf396ae996583c03f4ddf1b7da2813f4da3e1
- grip-provision 044076798f0d98367cb1f8517047218fe8c916add32cb076f47aad8c61ddb959
- web aggregate ca9e49eb92f5625cc09eb1423ebde3b276c8be0f5f4e11033a6af41b7f5872d1

Local isolated PG17/Redis8/Chromium158. No new order, payment, real shipment/cancellation/refund, external email/sharing or public deployment. Private integration branch only; main unchanged.
