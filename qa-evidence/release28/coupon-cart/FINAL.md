# R28 independent coupon Cart QA and direct component comparison

Frozen f8839b009fd94f0267ac92c71c1580db3a46c447, standard isolated local synthetic runtime. Actual Chromium 390/1440, own synthetic cart and authorized local Staff promotion setup only. No Checkout quote, order, payment, review, reservation, provider/outbound, real transaction or data, source/dev tests/DB/cache/launcher inspection. Four separate guest contexts, actual Cart operations only.

## Actual functional and authoritative pricing: PASS scoped

Actual staff normal UI created active QAR28TEN 10% code, separate QAR28OFF 15% disabled rule (never activated), later activated 5% automatic discount all products. No production promotion affected.

Both 390 and 1440 independent MOC-NATURAL qty1 cart:
- Base3,190,000. Unknown and disabled codes return real promotions/quote HTTP200 with INVALID_CODE, no coupon discount and unchanged exact SKU/qty/base total. UI “Mã không hợp lệ. Kiểm tra lại mã rồi thử lại.”, actual Continue disabled, visible Gỡ mã / re-entry. Cart preserved, no fictitious discount.
- Active10% actual quote200 discount319,000 total2,871,000, success and coupon code displayed, Continue enabled. Desktop actual summary and mobile expanded summary show distinct coupon row, not automatic row.
- Actual increment qty1→2: base6,380,000, discount638,000, total5,742,000, exact retained SKU. Remove coupon by Xóa mã: same qty2, base restored6,380,000, zero coupon, no error, Continue enabled.
- With the separate staff-activated automatic 5%, new independent carts actual base3,190,000, automatic159,500, effective unit3,030,500. Applying 10% coupon calculates303,050 against effective value, authoritative net total2,727,450. Both actual summaries show separate “Ưu đãi sản phẩm / Tự động · Giảm 159.500” and “Mã khuyến mãi / QAR28TEN · Giảm 303.050” rows and correct total. Remove coupon: automatic159,500 remains, coupon0, total3,030,500. No double counting.
- 25 observed promotions quote responses, all UI-associated; 29 observed checkout/order/promotion-related shopper responses total, zero POST checkout quote/order, no horizontal overflow on captured pages. Staff promotion creation was approved isolated synthetic scope only.

## Direct source visual comparison (fixture-qualified)

Existing local direct source renders supplied by commerce for 1031:445/516/571/642 only; no additional retrieval or source transfer. Native source frames 1440×1080 / 390×980, different fixture line count/products and coupon literal/amount. Measured coupon component colors/DOM sizes and manual source panel bounds, no claim entire frame pixel equality.

| Node | Source panel (manual native bounds) | Actual DOM | Result |
|---|---|---|---|
| 1031:445 desktop applied | 820×64 | 820.031×64.188 | Green exact bg rgb(229,239,232), border rgb(200,220,207), approx matching geometry, current dynamic code/discount. |
| 1031:516 mobile applied | 342×80 | 342×80 | Exact panel dimensions and same source green fill/border. |
| 1031:571 desktop invalid | 820×120 | 820.031×124 | Exact pink fill rgb(244,226,222); visible error/control. +4px panel height. Input545 vs source approx588 due extra Gỡ mã, Apply172×44. |
| 1031:642 mobile invalid | 342×140 | 342×124 | Exact pink fill, actual panel 16px shorter. Actual input143 vs source190 due extra Gỡ mã; Apply108×44. |

Success source text/rows and styles close; actual separate numeric automatic and coupon rows reflect authoritative API values rather than hardcoded sample. Invalid Continue intentionally disabled in actual versus black enabled-looking control in source; protects invalid quote until correction/removal, not counted as functional defect. Absolute panel y positions and product-list layout not compared as same fixture; extra Gỡ mã control changes layout and copy. Applied panel dimension/colors PASS; invalid component geometry PARTIAL relative to direct reference. No confirmed functional defect in scope; no global SRS/Figma acceptance claim. Only sanitized actual quotes/observations and hashes in repo, no raster or original source bytes transferred.
