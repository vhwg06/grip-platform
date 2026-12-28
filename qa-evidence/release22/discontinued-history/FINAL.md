# R22 independent discontinued Catalog ProductModel / historical Order regression

Frozen exact candidate 3426ea3a0c592a0b0bce924401239c155f278faa, tree bf7fcc39ccca52310ebcfda18f7f91295ee8f29b.

**PASS** for assigned historical ProductModel discontinuation backlog. Separate from Variant013 inactivation (R20) and separate from admin canonical Catalog ledger; do not double-count MODEL009.

## Canonical pinned SRS
Order/02-grip-order-srs.md:
- ORD-PUB-DTL-002: Order detail remains understandable even after current Catalog rename/reprice/inactivation/discontinuation.
- ORD-PUB-DTL-003: a historical line may link to current canonical product only when the reference is valid and public; broken Catalog references must not break Order detail.
- AS-03: existing Order line referencing Catalog product → product discontinued → historical Order detail remains readable.
Catalog srs_001_product.md §11: Active→Discontinued explicit terminal, operator-readable, absent public. SC-GREEN-MODEL-009: public list/detail absent, later publish rejected INVALID_PRODUCT_LIFECYCLE_TRANSITION, slug reserved.

## Actual current evidence
Actual ready synthetic ProductModel qa-r22-discontinued-history published, public PDP 200, selected red canonical SKU qa-r22-discontinued-red, fixed Pack reference VQA Pack 4 pieces/box, 99,000/box. Qty2 actual cart placement via authenticated own customer native Checkout, exactly one enabled order confirmation and accepted local fake COD receipt. Historical order own API 200, whole ordered line actual canonical snapshot taken before discontinuation. Native staff summary visible Ngừng kinh doanh → explicit terminal confirmation Xác nhận. Staff record archived; "Ngừng kinh doanh", "Không thể chuyển lại sang Đang hiển thị", retained slug and last default red/SKU/price, operator-readable only Xem dữ liệu sản phẩm and Xem trước buttons, no editable/public action. Fresh anonymous direct exact prior canonical route 404 and visible "Không tìm thấy sản phẩm", no wrong product redirect; category list 200 excludes product. Post-terminal normal repeat publication attempt 409 INVALID_PRODUCT_LIFECYCLE_TRANSITION; normal same slug different proposed draft 409 PRODUCT_SLUG_ALREADY_EXISTS; archived state unchanged.

Historical own API 200 after terminal. Exact snapshot equal byte-normalized content with full prior and later SHA256 identical 6ea2a130482148e56cc9eee96e71eebaa837a09b9e7e0c5665ca1717613c6607. Actual before/after ordered line product identity/name/ref, stable variant identity, red selected finish, SKU, Pack stable reference, quantity2 selling boxes, 4 pieces per selling box, unit price99,000 unchanged. Actual historical detail still displays name/red/SKU/2 box × VQA Pack/99,000 per box/4 pieces per box/198,000 line total, order 278,000 with 80,000 delivery; order status preserved Chờ xác nhận. Own history list through account's canonical "Xem đơn hàng của tôi" shows historical item/status/date/total and "Xem đơn" action; direct own detail tested before and after. List action shown, not separately clicked after list visit. Product-link optional per ORD-PUB-DTL-003: no product link in actual order line before or after, no invalid navigation, direct old public product shows unavailable. Staff retained reference only, no false public availability. AS-03 + ORD-PUB-DTL-002/003 scoped PASS; MODEL009 terminal guards corroborated, not additional scenario count.

## Method and evidence
User-approved isolated synthetic local fake-data only, ordinary actual UI/observed previously supported HTTP APIs. No implementation source/dev tests/DB/Redis/launcher internals/Figma. No real purchase/payment/shipment/provider/production/email/outbound or personal data. One local fake COD accepted; initial harness login/navigate race before any Add/Checkout/order action corrected by waiting for exact actual PDP heading and login settled, not a product defect. No duplicate or additional placement; candidate runner exited normally. Order ID/code, buyer contact redacted; only synthetic catalog IDs/refs needed to compare exact stable identities. 

Actual evidence actual-results.json commit facea54a29a1280bc25dfb1dbaa83049fac1c98e. No current product defect in delegated historical scope, no full acceptance claim.
