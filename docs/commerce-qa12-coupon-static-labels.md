# R16 final scoped Checkout Coupon Applied static labels

Base frozen R15 `afad78999a11e90a4c5f4880810786f962e6f1c3`. Source known Figma node 1031:445 desktop applied state, private native 1440×1080 render SHA-256 5b813d3b28af3e05ade1118e95c2bd56eb159638d50443efc4366c1c5b29a676. No source PNG in repo; no quota retry. Prior R14 and R15 dev reports document original/current fixture mismatch and fixed geometry.

Pinned SRS checkout/Promotions reconciliation specifies focused transaction environment, visible/removable coupon and commercial correctness but not these literal labels. Exact equivalent applied desktop labels now: **Đơn hàng** (heading and region accessible name), **Tổng tạm tính** (provisional live total before accepted quote; subtotal and quote semantics unchanged), **Tiếp tục** (CTA), **Xóa mã** (remove coupon button). Existing `appliedDesktop` gate only. Other states and mobile retain prior labels; no CSS changes, no invented offer/delivery context, no replacement fixture, no hidden product actions or fake data. Source screenshots not implementation assets.

Actual live production build PASS, Svelte check 0 errors/0 warnings. Real isolated PostgreSQL/Redis, exact R15 API, Chromium 158.0.8127.0. `frontend/tests/commerce/coupon_applied_visual_browser.py` **2/2 PASS at 1440 and 390**: exact accessible desktop labels, keyboard focus and Enter for removal/continue; invalid code disabled, applied 5% (407,500, total 7,742,500), keyboard increase reprices (567,000; 10,773,000), removal and restored focus/old labels (11,340,000), reapply and continue buyer, actual keyboard product removal (319,000; 6,061,000). No placement or real payment, no JS errors/overflow. Adjacent screenshots and both geometry files byte-identical to R15 developer evidence. Desktop applied screenshot manually inspected; exact four labels achieved. Source facts and dynamic fixture differ, so no exact pixel score or broad visual parity claim. Independent QA remains separate.

| Actual local developer evidence | SHA-256 |
|---|---|
| coupon-applied-1440.png | e02f6e2e89e335f0cc19e78754f98988113f141f21ab7e72221a12645b256765 |
| coupon-applied-390.png | cab7007395a39a640f2a9dbc6de6c3e9778122cba61d0d298fe20139cd3cb9d1 |
| coupon-invalid-1440.png | 3957379c615d0588aa8d6e2ec9ed3e1e5bc81bb16a40ab7c279ef637d2e7191e |
| coupon-invalid-390.png | 73f4d6bcfc76127e8ac66ccdd2d5ce8ed8bcbb79ade19b3d384858b74ad0d3bd |
| coupon-removed-1440.png | 65928960df51a3a66b0914c2f5da501e0a9dc080b331ab59ff6a342e391f88b6 |
| coupon-removed-390.png | 785b84e5c684058f95f9f988b68ea2a65d4e6f32b2474c80920980191a7665fd |
| geometry-1440.json | 8b86679f890ae7b6c54ad1c3c86b3380163ff05c39c7ce347485e73681f77e4f |
| geometry-390.json | e9868f5bd0de107e43a9c2f8f15764ac9ac4b3594f7d271e9a78c62fa56531d6 |
