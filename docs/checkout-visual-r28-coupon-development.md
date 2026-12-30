# R28 Checkout native coupon visual compliance: measured limited repair

Base exact R27 `a20557c7528235cfeb5a12195043c274e2069928`. Inventory restricted to already locally accessible native direct / earlier corroborated source (no source retrieval, Figma call, transfer or denied workaround). Native direct individual SVG local bytes verified against previously pinned manifest `3dced1bfc7fa3dbd99e01985a6f1a4cc9b6d1d71`:
- 1031:445 applied desktop 1440×1080, Git blob fcc2044fe87e0d16188adabd3a34113b5e7bbbf3
- 1031:516 applied mobile 390×980, a20b253aa29747ae03574627a868fe8018f06a42
- 1031:571 invalid desktop 1440×1080, 5483db15b096218603ff7f0576781ed0df212f1a
- 1031:642 invalid mobile 390×980, 9eb9dd28aa7b904c9ebd47791dabffb31a91ac14

Source is a native static SVG raster derivative with exact blob provenance, not Figma live screenshot pixel-cert. Other accessible loaded/Buyer/Payment/Review designs have common layout already covered; no other changes chosen without fixture-independent evidence. Prior required Save-for-later, disabled invalid CTA, actual unknown delivery, varying product metadata and promotion facts intentionally stay. Source and actual product names/prices/icons differ, so no whole-screen pixel claim or forced dynamic y/row offsets.

## Measured before and after: two scoped, material coupon gaps

Baseline exact R27 frozen production bundle measured before any edits using same isolated actual API/cart fixture, 1440×1080 and 390×980. Existing summary aggregate "Giảm giá" combined independent promotions, contrary source clearly separate product offer and coupon. Actual `Pricing` and Rust promotion API expose independent server `automatic_discount_vnd` and `coupon_discount_vnd`, regular amount and total. Cart-only display now separates actual nonzero automatic savings, current coupon code and genuine savings; no auto row when zero, no inferred merchandise value, no coupon-based shipping double count, no changes to totals, quote/consent/payment, nor other checkout stages. A valid no-merchandise-discount coupon is described as checking efficacy when choosing service, not fake savings. Source mobile one-line coupon amount and code/recheck copy; actual prior long wording wrapped. Use concise source copy with accessible applied announcement, exact sampled source success/error palette and compact dimensions/gap. Retain invalid typed token, explanatory text, remove action and disabled CTA.

| Metric | Native source | R27 baseline actual | R28 candidate actual |
|---|---|---|---|
| Applied desktop height | 64 | 68.1875 | 64.1875 |
| Applied mobile height | 80 | 86.375 | 80 |
| Applied mobile status height | one line | 36.375 | 18.1875 |
| Green fill/border | #e5efe8/#c8dccf | approximated mix | exact |
| Red fill/border | #f4e2de/#e9b5aa | approximated mix | exact |
| Product vs coupon summary | separate | aggregate | separate actual component values |
| Invalid CTA | dark visual source | disabled | deliberately disabled |
| Y offsets/product facts | source fixture | dynamic | dynamic; retained correct Save controls |

## Actual verification

Exact R27 API executables with exact frozen R27 web for baseline, isolated new R28 live frontend for candidate, fresh synthetic PostgreSQL/Redis/Chromium. `npm run check` 0 errors/0 warnings, live build PASS, `npm test` **68/68 PASS**. `coupon_native_visual_browser.py` baseline 2/2 and candidate **4/4**: native 1440/390 each coupon-only invalid preserved code/disabled gate, actual GRIP10 407,500 on 8,150,000 => 7,742,500, quantity reprice 567,000 and total10,773,000, keyboard removal restored focus and total11,340,000. A separate genuine local synthetic automatic 10% + coupon5% actual API and rendered UI at both widths: regular8,150,000, automatic815,000, coupon366,750, total6,968,250; no aggregate confusion or total recalculation, true source labels. Coupon-only has no automatic offer shown. Actual candidate screenshots inspected. No checkout quote, placement/order, review submission, payment/reservation, production/outbound, source retrieval or real data. Only local synthetic staff promotion and Cart pricing fixtures. Other stages unchanged and not newly visual-verified; independent QA separate.

Local screenshots hash inventory (no images or private IDs committed):
| Evidence | SHA-256 |
|---|---|
| R27 baseline applied desktop | 3f3897a387885ad3eccd7202b779c2a1339f9fb2e54120d99e4f4ce617c5681a |
| R27 baseline applied mobile | dc45289bba972f4995dd2ded8eeb5db18dc3ab9d6d6ba2ed45fa05a64d04f109 |
| R27 baseline invalid desktop | 3ecd56e25553722c8d9510bd86e38b4bb6bd10e7915f14a3ebba173781fbcf93 |
| R27 baseline invalid mobile | 950f47ed2376b3a4fd15c3a3af16653e82bdaa15891b93df3b4bbd6f71cd6abd |
| R28 actual applied desktop | 7d407e5744cb0316809f81bfd77601b86cfc8efecbb5261a7429f4f93c795dff |
| R28 actual applied mobile | 8793f0acd5c8485b16f8411b995ed98db323f238cae1f71497d0c7e268a5d3c5 |
| R28 actual invalid desktop | 21875f4c6ab15f2443cf936cf5b99b3e696abad6fbefede5c478d43524303a74 |
| R28 actual invalid mobile | 87cd54f9cba15018ba2b12312dabf23f498a213403222ed3f430f48b6606c05e |
| R28 combined desktop | a0c553d00456c607dbb73a8e035da88a5773c116dba9204caa4879cd66c42be4 |
| R28 combined mobile expanded | b757ce7403a71467c35d312863e8a61ffadda647bb36208beed4585c3de9a4b5 |
