# R17 Checkout visual development lane (source-backed, actual pre-placement)

Base frozen R16 `ded992fde9768f2d2f95fbea86906d7ed577a2f4`. Private branch checkpoints: shell/cart `e54853e9e63651585ed985e35d2d6172899d2881`; form/review `f469e6e32a12666f978f9a5f20979d5967c33cd3`; pending/assembly regression `072b68bfda53d6bdf08a38cc050c0f672f30d35a`. Original archive remained private; source native dimension direct SVG raster derivatives and corroborated composite crops, not Figma screenshot API, no source raster bytes in implementation or repo. This is targeted developer evidence, not independent acceptance or exact pixel identity.

## Source/state matrix

| Exact source IDs | Implemented and actually exercised | Remaining source-specific limitations |
|---|---|---|
| 864:4553/4554 loaded; 1030:233/304 entry; 1031:445/516 applied; 1031:571/642 invalid | Shared focused shell desktop/mobile, offwhite canvas, Cart copy, stable desktop 408×720 summary at x968/y160, mobile compact summary and keyboard disclosure, unboxed rows with exact qty under copy, dark CTA, compact coupon affordance and valid/invalid resolved feedback. Live both widths. | Actual product imagery/fixture and price rows differ. Required Save-for-later remains visible; no fake automatic discounts. Distinct coupon invalid variants use existing authoritative error mapping; only invalid code actual visual rechecked in this lane. |
| 864:4868/4872 Buyer; 878:7784/7832 invalid | Real buyer fields, native validation, saved-address/recipient/address before service, genuine server selection & immediate indicative fee/total, business context card. Both widths. | Actual backend-required area, method, slot, eligible assembly and note fields make form longer; no fake ETA or automatic address inference. |
| 864:5014/5015 Payment; 1102:274/307 business; 1113:1239/1274 terms accepted | Actual supported COD and explicit dev-only sandbox, selectable method cards, real unchecked disabled CTA/check→enabled, current canonical shipping/total/slot. Both widths. | Source bank-card illustration/label is not the runtime tender contract; no card collection or real provider. |
| 864:5240/5241 Review; 1077:20543/20591/20637/20692 business | Real buyer/email/phone and delivery/payment separate recap sections, business card and valid quick-change, reviewed acceptance and right/bottom order summary with gated CTA. Both widths. | Optional email is shown only from session draft (existing order API contains no email field); no claimed email persistence or sending. No fake warranty/policy; no order placement in visual test. |
| 1087:21261/21335 accepted handoff; 1087:21391/21462 revalidation | Real accepted typed-Pack quote, canonical composition drift 4→5 rejected until return/rebuild, old/new visible, explicit reack, same quote carry and changed date invalidation. Both widths. | Never arbitrarily mutate accepted historical quote qty; current Pack revalidation form remains explicit. |
| 864:5500/5503 success and 1077:20749/20762 business success | Focused checkout shell without exit on completed route, existing receipt semantics maintained. | No new order or receipt exercise authorized in this lane; source success-specific green receipt/body parity not claimed. |
| Other composite source states | Existing distinct coupon error, business unavailable, pack recovery and payment recovery semantics retained; source common shell/layout applied. | Not individually source-state/pixel verified; no synthetic fabricated policy, service or quote facts. |

## Actual verified developer tests

Sandbox isolated actual R16 backend executables, new R17 live production frontend, PostgreSQL + Redis, Chromium 158.0.8127.0. No newly placed orders, no outbound email, actual provider or payment. `npm run check` 0 errors / 0 warnings; production live build PASS; `npm test` 49/49 PASS.

- `coupon_applied_visual_browser.py`: 2/2 390/1440 actual final run; loaded, open, invalid, valid 5% 407,500 on 8,150,000, provisional total7,742,500; quantity reprice 567,000 on 11,340,000; Xóa mã returns 11,340,000; keyboard reopen/reapply and continue Buyer; real line remove and reprice. Collapsed mobile summary disclosed via keyboard. Desktop 64 header, summary 967.97/160/408.03/720, CTA220×48; mobile header64, summary x24/y265/w342, no horizontal overflow.
- `checkout_stages_visual_browser.py`: 2/2 390/1440; actual member's business selection and quick-change, genuine optional entered email in review, native invalid phone, selected HCM option fee80k immediately before quote, actual accepted quote8.23M, terms checkbox gate and keyboard toggles, review CTA location, no order request.
- `pending_cart_browser.py`: 6/6 (both widths × actual delayed resolve success/retry/discard); no optimistic duplicate or lost SKU, direct checkout blocked while unresolved.
- `assembly_consent_browser.py`: 2/2 exact Dark qty2 selection, 300k assembly fee, changed slot revokes consent; no quote until reconfirm, actual new quote verified, stops at review.
- `handoff_pack_review_browser.py`: 2/2 actual staff-member typed fixed Pack accepted quotation, old Pack4 unchanged, current5 drift blocked and explicit rebuild/review acknowledge, same quote preserved; changed slot requires reack; stops at review. Existing production browser harness placement path preserved, not executed in this visual lane.
- Total 14/14 actual browser cases in final scoped developer candidate (pre-placement). Actual runtime visual images inspected. Independent integrated retest remains required.

## Actual local evidence hashes

Image bytes remain local/private. Paths relative to isolated developer evidence directory (no PNG commits).

| Evidence | SHA256 |
|---|---|
| cart-loaded-1440 | cc0742ed1e5a254d1ec810bbca30afd292c938e384fa125f3f31d7d742689a71 |
| cart-loaded-390 | 427dc942677733198933f1c4791da62a33fe232ca5a506003783cea51fcb554a |
| coupon-applied-1440 | 3f3897a387885ad3eccd7202b779c2a1339f9fb2e54120d99e4f4ce617c5681a |
| coupon-applied-390 | 489c231cc51ba0bce200888e6f6be7c4b5d089edccbc06f5e1d649df30ad813a |
| coupon-invalid-1440 | def5fa70b8fcf2eb6fad851cccf3de35c5501eda1cd3a78b64b97c31cbbe9370 |
| coupon-invalid-390 | 55a706578c90432bcc7203c89a8da2b97a969a9f576943a075d31e50f9b97726 |
| buyer-1440 | 3366890be55467765ddecc72c2ac4ce3797ce0ea2eeaed87f74614a71d30e048 |
| buyer-390 | f8a45b72d9167e22eb8d2d8d9b91120a9e000249a0cf8a3f81b88753f330605d |
| payment-unchecked-1440 | 5dda97977f6ff8c652caf2dc1043704b4d98d603afd2f315647bb0202a16886b |
| payment-unchecked-390 | c508ec490cfa66669008e9f18a9bbaae0df946a73736da8f15d909ee3aeb8312 |
| payment-checked-1440 | 81d1fd4512b8c38310aa8e5c7e448440f65d16c04fcc096cf5878c21634e0ced |
| payment-checked-390 | 88cc13569466ca1bdf76fa9f4c55dabcdf27962ef7eb3621cf900470019bbe75 |
| review-1440 | 299cd26e61e1d3c14785f9c7fd8717058100f0d14905b861c7e1b6925b8dbb04 |
| review-390 | 71aafbfa605a66cbaaf51577700ae581837371aee4a0db102e4a2d596182de05 |
| handoff Pack revalidation 390 | e07911249eed93f5940dad09f3a97a0121d3e5a232b9ef754ec4e425c2149e31 |
| handoff Pack revalidation 1440 | c083a2db1859253c67f52105fcccf210811906fe83c21b9f416f111ac207a989 |
