# R15 Commerce follow-up: Checkout Coupon Applied (1031:445)

Base frozen R14 `14bc230ab7f3fca270db276daf8b34639a7e3c96`; product + test checkpoint `b4bd8d670d6ca66add6ee7863ed00f214fb5ac40`. Original private source render node 1031:445, native 1440×1080, source SHA-256 5b813d3b28af3e05ade1118e95c2bd56eb159638d50443efc4366c1c5b29a676. Source never copied into repo, no Figma quota retry. See previous `docs/commerce-qa10-coupon-visual.md` for original/actual fixture and known limitations.

Pinned Checkout SRS explicitly leaves screen layout, copy, stepper and navigation hierarchy to UX; this source H1 is consistent with current Cart review stage semantics. Exact observed desktop applied copy now **Kiểm tra đơn hàng** and **Xác nhận sản phẩm, số lượng và giá trước khi tiếp tục.** One real semantic H1; document title stays consistent. Desktop valid applied state only, breakpoint 1024px; no claim about other Figma states/mobile. Invalid/removed/mobile retain original H1. Row layout reuses existing controls, dynamic imagery, prices, configuration/Pack, qty, remove and saved actions. Quantity below product copy (single bordered group). Remove right of copy, Save for later remains visible and accessible (not present in source, retained functional requirement). No fake promotion detail, forced data-dependent offsets or source-product substitution.

Physical actual browser measurements (same synthetic 2 lines qty1+2 GRIP10 5% fixture):
- Desktop first copy x160, y324; quantity x160, y375.984, 74×32 px; remove x584.03 (source x584). Source uses quantity at x160, y376; exact content and row y differ due real data/required Save action.
- Header 64px, summary x967.97 y160 w408.03 h720, CTA 220×48 ink, valid coupon green strip remain as R14.
- Original applied fixture product names, images, pricing and offer rows differ; no exact pixel score or broad visual parity claimed.

## Actual developer tests

`npm run check` 0 errors / 0 warnings. Production live build PASS. Real local R14 backend executables, new R15 frontend production bundle, fresh isolated PostgreSQL/Redis, Chromium 158.0.8127.0. `frontend/tests/commerce/coupon_applied_visual_browser.py` **2/2 PASS at 1440 and 390**, ordinary authorized synthetic staff/customer browser UI. Invalid code blocked; 5% valid coupon 407,500 and total 7,742,500; quantity Via Tab remove → save → increment Space repriced coupon to 567,000 total 10,773,000; keyboard remove coupon with Enter restores input focus, original H1 and 11,340,000; reapply continues buyer via keyboard Enter. Return Cart and keyboard product removal produces one exact retained line, 319,000 coupon, total 6,061,000. Single H1/title, tab controls, no JS errors or horizontal overflow. No real order-placement or payment. Existing mobile applied screenshot byte-identical to R14 developer test (SHA below). Invalid desktop/mobile and removed mobile screenshots also identical. Independent QA still required.

Developer actual screenshot/hash inventory (source and previous QA untouched, local-only image evidence):

| File | SHA-256 |
|---|---|
| coupon-applied-1440.png | 041b0c4fe56a389b8121f9c93fdb7c950de5a99f097d76663db41d224b292724 |
| coupon-applied-390.png | cab7007395a39a640f2a9dbc6de6c3e9778122cba61d0d298fe20139cd3cb9d1 |
| coupon-invalid-1440.png | 3957379c615d0588aa8d6e2ec9ed3e1e5bc81bb16a40ab7c279ef637d2e7191e |
| coupon-invalid-390.png | 73f4d6bcfc76127e8ac66ccdd2d5ce8ed8bcbb79ade19b3d384858b74ad0d3bd |
| coupon-removed-1440.png | 65928960df51a3a66b0914c2f5da501e0a9dc080b331ab59ff6a342e391f88b6 |
| coupon-removed-390.png | 785b84e5c684058f95f9f988b68ea2a65d4e6f32b2474c80920980191a7665fd |
| geometry-1440.json | 8b86679f890ae7b6c54ad1c3c86b3380163ff05c39c7ce347485e73681f77e4f |
| geometry-390.json | e9868f5bd0de107e43a9c2f8f15764ac9ac4b3594f7d271e9a78c62fa56531d6 |
