# R30 independent tracking safety and corrected layout

Candidate b05a659c5d6179e6210f996da248e26ef02deb3b, actual isolated standard localhost Chromium390/720/1440. No real transaction, order/review/payment/outbound, no code/dev tests/DB/cache/launcher introspection. Exactly one ordinary clearly fabricated nonexistent reference and fake phone through intended form. Never pressed retry and no second lookup; resized same failure.

## Actual scoped acceptance — PASS

- Initial actual title “Theo dõi đơn hàng”, guidance and privacy helper, two normal fields order reference and purchaser phone, CTA “Tra cứu đơn hàng”, order-history link. SRS ORD-PUB-ACC-002 allows email OR phone; sampled phone contract not broadened.
- Single actual POST /api/v1/orders/lookup 404 generic “Không tìm thấy.”, no returned private order detail. Actual UI shows dedicated tinted safe status panel “Không thể mở đơn hàng” and generic correction guidance, distinct “Thử lại” CTA. Status panel has role=status, radius8, no raw backend error details. Both entered synthetic values retained unchanged, after resize to all three widths.
- At 390/720/1440 from phone field, actual Tab focuses “Thử lại” button with 2px solid outline; not activated. All measured views document scrollWidth==viewport. 
- Actual history back link works, bounded GET /api/v1/orders/page?limit=10 200 zero rows, honest empty; no second lookup or other order action. Positive populated lookup, existing-private-order mismatch and cross-own checks unverified.

## Existing corroborated derived structural comparison (no original pixel claim)

Only previously materialized local source crops 967:5027–5030; no original or new retrieval/transfer. Actual screenshot geometry measured at identical 720×760 and 390×760. Sample input values are intentionally different synthetic fixtures.

| Nodes | Before R28 gap | Corrected R30 actual vs derived |
|---|---|---|
| 967:5027/5028 initial | Generic title/back-first/beige/main, short/full-width CTA | Correct near-white tracking container, title/guidance/privacy helper. At720 input x64 w592 h52, y234 vs ref236 (-2), second y340 exact; at390 x24 w342 h52, y226 vs ref228 (-2), second y328 exact. CTA194×48 exactly x64/y428 or x24/y416; source-aligned. |
| 967:5029/5030 failure | Plain red error below generic CTA | Actual dedicated role=status panel x64/y420/592×78 at720, x24/y408/342×100 at390, source-aligned; retry actual174×44 x64/y526 or x24/y536 exactly. Actual error background rgb(242,227,222) vs derived sample rgb(243,228,223), red text rgb(166,61,50) exact derived dominant. |

Residual visual differences: global storefront header (search/cart/menu) instead of reference-specific Account header and labels; actual bottom "← Đơn hàng của tôi" back link rather than initial sign-in history and failure support link; phone-only label/corrective text versus source email-or-phone wording (valid SRS OR), body/font minor differences, first input -2px. Actual 1440 layout centers 592-wide form, no reference at that width. Main targeted visual structure and all functional safety checks PASS, full derived frame fidelity remains qualified, no original pixel equality or overall SRS/Figma claim. Evidence JSON only sanitized geometry/control/hash/network metadata; all raster files stay local.
