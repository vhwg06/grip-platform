# R11 independent commerce extended: U-N02, U-N04

Frozen candidate a26d27a558f338d0ff183c30c9e1de257328d463. Actual isolated UI and observed HTTP only, canonical Promotions 02 §§4,5,7,10,11 and invariants PRO-I01–I06; Order 02 §§8,9,16 ORD-FUL-001/002, ORD-PAY-001/002; G56 plan U-N02/04. No implementation, developer tests, DB/cache, launcher inspection. No checkout placement, shipment, refund or external commitments by this QA. Synthetic staff-authorized promotions, quote only. Two viewports 390 and 1440.

## U-N02 adopted V1 effect matrix — PASS_SCOPED
11 assertions PASS, zero FAIL, one additional raw OBSERVED fixed-quote record; 217 observed HTTP responses, zero POST /api/v1/orders. Quote effects observed directly:
- PercentageOffOrder: current same R11 independent prior commerce lane actual 10% synthetic QAR11TEN, 300,000→270,000 pickup fee0 (qa/release11-commerce business-promo-live.json). Not recounted in 11.
- FixedAmountOffOrder: QAR11FIX 100k, Mộc natural regular3,190k +delivery80k -100k =3,170k actual quote HTTP200.
- FreeShipping: QAR11SHIP waived exactly delivery80k; merchandise discount0; total3,190k, HTTP200.
- FixedAmountOffProduct: actual selected Mộc automatic200k, base unit3,190k unchanged, effective2,990k; stacked coupon100k +80k ship →2,970k.
- PercentageOffProduct: fixed auto disabled; category Ghế băng auto5%, base3,190k, discount159.5k, effective3,030.5k; free-shipping coupon waived80k and quote total3,030.5k.
- 5m fixed coupon clamps at applicable remaining3,030.5k; automatic159.5k, merchandise0, normal fee80k remains; quote80k.
- Staff duplicate normalized input '  qar11fix  ' visibly rejected 'Mã này đã được sử dụng.'; subsequent list contains canonical QAR11FIX once and no QA Duplicate. Customer same normalized text successfully evaluated canonical code QAR11FIX at exact100k. This is ordinary UI authoring+readback evidence, not database uniqueness test or independent attempt to bypass frontend rules.
- Replace QAR11CLAMP with QAR11SHIP on actual cart: one code only, old removed, merchandise3,030.5k.
- Selected Cella-only coupon200k: Mộc cart displays 'Mã không áp dụng cho các sản phẩm này.' and retains3,030.5k; Cella actual cart gets200k plus same category automatic159.5k →2,830.5k, visible applied code.
- No current placement redemption/history re-execution; prior R10 G30 actual evidence retained independently. No proof every overlapping automatic conflict rule (explicitly no V1 configurable combination graph) or full SRS. No new defect identified in scoped checks.

Durable raw promo-first.json e47dc16; promo-final.json b6b457f; promo-harness.py is independent helper, interactive actions reflected exactly in evidence and checks above. Local synthetic screenshots: fixed-review, shipping-review, auto-fixed-stack, duplicate-normalized, normalized-review, auto-percent-free-shipping, clamp-review, one-coupon-replace, scope-negative, scope-positive PNG. No screenshot is claimed durable if not archived.

## U-N04 existing split — PARTIAL; mixed/terminal and payment-state subcases BLOCKED
Coordinator-confirmed opaque disposable declared split fixture (existing Order prepared independently). Observed primary customer and staff actual UI/GET, 23 HTTP responses; no mutation of order/group or payment. Two groups preparing, date 2026-12-29; natural and dark both qty1 explicit SKU MOC-NATURAL and MOC-DARK. Canonical customer primary pending maps to Chờ xác nhận, staff same, both detail group statuses independently Đang chuẩn bị; total6,460,000, COD separate from lifecycle. No false completed status in this observed pending split; payment is payment_method cod, not a payment-state or proof of paid/refund projection. Existing fixture lacks partial-completed/one-terminal group state. Do not create shipment, simulate transition, place another order or invoke refunds to manufacture it. Thus U-N04 only initial split/current status and method separation proven; partial-complete and all groups terminal and payment/refund status remain untested/conditional. No issue inferred solely from absent provider state. Evidence split-existing.json 9bc0a53 and split-observe.py 099d9c8. Local screenshot CUSTOMER.png STAFF.png synthetic.

No visual source equivalence/full SRS acceptance claimed.