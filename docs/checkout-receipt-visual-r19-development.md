# R19 Checkout B2B receipt visual repair

Base frozen R18 `55a00de9599e76e471f3a9f96f5267ade9c29db0`; independent R18 QA `49e73465249397c351b9d34f52c0ef21d944b7ec`. Direct source nodes 1077:20749/20762 from pinned source tree `3dced1bfc7fa3dbd99e01985a6f1a4cc9b6d1d71`; exact local user-provided SVG Git blobs matched source IDs (desktop a14f6c252748432bb3c5e56ebd1c9959578c9796; mobile e86f21416cafaca4cc1d89c0305de38984a8c3b0). Native raster derivatives source dimensions 1440×680 and 390×620. No Figma calls, no source or actual screenshot bytes or runtime private IDs committed. Source/data visual parity remains conditional, not blanket pixel or full-design acceptance.

Scope actual historical B2B success only (business and/or quotation in immutable order checkout snapshot). Centered success region, source sampled pale-green #e6efe7 and border #c9dccf, existing success #2f6b50 heading/ink #24211d CTA; genuine order reference, real total, actual optional coupon (if saved and positive), concise business/quotation card INSIDE success region; retain actual Pack details as compact historical content. Full genuine backend quotation UUID wraps instead of inventing short code. Only actual phone lookup is described (no unsupported email lookup/persistence). "Xem đơn hàng" exact visible/accessible source link targets the actual order. Standard/personal receipt branch and errors retained; no API/DB, payment/provider or Order detail changes.

## Actual scoped test

Exact R18 backend and R19 live production frontend with isolated PostgreSQL/Redis and Chromium 158.0.8127.0. `npm run check` 0 errors / 0 warnings; live production build PASS; `npm test` **56/56 PASS**. Normal QB-PACK drift/recovery/reack confirmed and one explicit `--place-fake-cod` local synthetic order after actual current Pack approval, COD only. Owner-scoped order list +1; exact historical business/quote/Pack/total visible at native 390×620; same order reloaded at 1440×680 with real GET /orders/:id preserving actual snapshot, order list unchanged and exact link navigated to detail. No actual payment/shipping/provider/production/outbound or real data.

| Metric | Source desktop | R19 actual desktop | Source mobile | R19 actual mobile |
|---|---:|---:|---:|---:|
| Native viewport | 1440×680 | 1440×680 | 390×620 | 390×620 |
| Success panel x/y/w/h | 360/136/720/468 | 360/136/720/482 | 24/136/342/428 | 24/136/342/482 |
| Panel fill / border | #e6efe7 / #c9dccf | exact | #e6efe7 / #c9dccf | exact |
| Heading color | #2f6b50 | exact | #2f6b50 | exact |
| CTA width/height/fill | 260/48/ink | exact | 302/48/ink | exact |
| Whole panel/CTA visible within native viewport | yes | yes | yes | yes |

Actual height expands naturally by 14 desktop/54 mobile for real UUID and preserved Pack metadata; no fixed clipping or fixture substitution. Actual screenshots inspected. Independent integrated QA still required.

Evidence SHA-256 (images local only):
- receipt-context-1440-viewport.png and full: fdc715a89d0a5f9802478020ba4ac76258c0de8194073e79cd84a4b970dbcf21
- receipt-context-390-viewport.png: 64d9fb3c2f671da06a5605fe249a8b00e0855e205c9aa8c18d571a3a7456c7e2
- receipt-context-390-full.png: 979def2b8c9ed618dd7316b44ee691007cc721770839b6b62ad517fdc1664a26
- receipt-geometry-1440.json: 4bafdd2c8180df20de7cb935260668fd11595627217719731a2239d66be13572
- receipt-geometry-390.json: ba4d8c7a6706999520b6f5cd906e91aab70ff01a67912f5c4be65e74164470f7
