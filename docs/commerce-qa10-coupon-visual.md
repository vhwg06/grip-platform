# Commerce visual repair: Checkout Coupon Applied (1031:445)

- Developer base R13: `62817142841b09a52be9623484fde964145579b5`; tested scoped product checkpoint `7552615799e750d0136a61b356f315a3200af142`.
- Reference: privately supplied verified native Figma 1440×1080 render, node 1031:445. SHA-256 `5b813d3b28af3e05ade1118e95c2bd56eb159638d50443efc4366c1c5b29a676`. No original images included in code or this repository. High-fidelity design context unavailable due exhausted Figma quota; screenshot only, not full source acceptance.
- R13 actual reference state: actual Mộc ×1 / Noma ×2, GRIP10 5% (subtotal 8,150,000; coupon 407,500; provisional total 7,742,500), no delivery selected, native 1440×1080. Source different POÄNG/LÖVBACKEN products and values. No pixel score or exact visual compliance claimed.
- Pinned Checkout SRS Promotions reconciliation §3–4 mandates compact coupon affordance, visible/removable resolved discount, focused transaction environment, semantic stages and progressive disclosure. Desktop cart focused header applies regardless of coupon so applying/removing does not switch shell; unchanged mobile and non-cart headers. Valid coupon strip displays canonical resolved code/effect with remove action, not an editable success accordion. Invalid/pending/removed state remains editable. Dynamic product imagery, qty, save-for-later, shipping and canonical totals preserved. Desktop valid applied layout only; narrow breakpoints do not pretend to match unseen Figma mobile frames.
- Existing foundation tokens reused: surface #fffdf9, subtle #f1ece4, ink #24211d, success-based green tint. No fake discount or shipment rows added; no fixed pixel offsets depending on synthetic product metadata.

## Actual developer verification

Live production Vite build, exact R13 backend executables, isolated PostgreSQL/Redis and Chromium 158.0.8127.0 (fresh synthetic test cluster). `npm run check`: 0 errors / 0 warnings; `VITE_API_MODE=live VITE_API_BASE_URL=/api/v1 npm run build`: PASS. Browser test `frontend/tests/commerce/coupon_applied_visual_browser.py` on 1440 and 390: 2/2 PASS, actual user cart and staff-approved synthetic 5% coupon with ordinary UI only. Invalid code blocks checkout, resolved state displays 407,500 and 7,742,500; quantity change revalidates 567,000 and 10,773,000; remove returns 11,340,000, restores input/focus, reapply continues buyer step without order placement. No JS errors/horizontal overflow. No live publish, email, or actual payment/order.

| Desktop metric | R13 actual | Figma reference | Repaired actual |
|---|---:|---:|---:|
| Header height | 72 | 64 | 64 |
| Summary x/y/w/h | 968/161/408/407 | 968/160/408/720 | 967.97/160/408.03/720 |
| Summary fill | white | subtle | subtle |
| Coupon strip | editable accordion | x64, y704, w820, h64 | x64, y680, w820.03, h68.19 |
| CTA width/height | 158.41/48 | 220/48 | 220/48 |
| CTA y | 807 | 824 | 804.19 |
| CTA fill | amber | ink | ink |

Remaining differences: exact copy/content/line arrangement and per-row summary spacing differ; product photos are real fixture assets, not original product illustrations. No automatic-product discount asserted when fixture has none. Different facts and source quota preclude exact pixel acceptance. Independent QA to retest integrated candidate.

Evidence generated in isolated local developer runtime (original and previous QA untouched); screenshots not committed:

| File | SHA-256 |
|---|---|
| coupon-applied-1440.png | 791a0f1001ef6f6c13bee81573b23955f4e7d4686a59b84d2eecf032332666a7 |
| coupon-applied-390.png | cab7007395a39a640f2a9dbc6de6c3e9778122cba61d0d298fe20139cd3cb9d1 |
| coupon-invalid-1440.png | 3957379c615d0588aa8d6e2ec9ed3e1e5bc81bb16a40ab7c279ef637d2e7191e |
| coupon-invalid-390.png | 73f4d6bcfc76127e8ac66ccdd2d5ce8ed8bcbb79ade19b3d384858b74ad0d3bd |
| coupon-removed-1440.png | 196886a04a84c00d566bdb19255b47c461517958d1ff6e285dac5a0bd19bcd86 |
| coupon-removed-390.png | 785b84e5c684058f95f9f988b68ea2a65d4e6f32b2474c80920980191a7665fd |
| geometry-1440.json | 9587728938422fa23256f30a43d3ee4eefc4f55a390200ec93b627d785218ba0 |
| geometry-390.json | d7a4e2e004e72cb3b06028ae2c9136f03e3f47d03b61d6dd3b51ce606d4d689d |
