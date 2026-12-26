# Release6 API / real-product QA summary
Candidate acf89a0fc854db565cd49e562d9ab06cfadf5f53. Tests on actual isolated running GRIP with synthetic fixtures; original canonical SRS + provenance-verified Gherkin only. No implementation or developer test files, direct DB/cache, or real external transaction. Scope not sign-off.

## Exact Catalog BDD
See raw durable `catalog-results.json` and independent `catalog.py`.
- SC-GREEN-GENERATION-001 through 008 all PASS, including 101 combinations warning, 1001 rejected 422, actual 499 persisted then two rejected 422 with 499 unchanged; selected generation, existing classification and mixed result validated.
- SC-GREEN-BULK-001 PASS (three selected actual UI bulk price writes; all three report updated and persist 400,000 VND).
- SC-GREEN-BULK-002/003/004/005 UNTESTED / fixture and runtime blocked. Do not certify these. No test defect established for them.

## Defect R6-API-01 (medium, current UI action freshness)
See raw `cross-interactive.json` saved before cloud reset. ORD-RSC-004 / ORD-ACT-001. At desktop Chromium, customer's order detail route; normal order was pending and reschedulable, user opened reschedule control and selected a valid future option; separate authorized staff confirmed order then advanced fulfillment group to in_transit. Customer submitted stale reschedule. Expected rejection, original date retained, latest actionable state and fresh order-level eligibility shown. Actual: request rejected, original date unchanged, group state updated in_transit; canonical own-order read confirmed status and can_cancel:false, yet view still displayed “Chờ xác nhận” and Hủy đơn hàng control. Product's own “Tải lại thông tin” only reloaded fulfillment; stale header and cancel control remained. Full browser reload fetched order + fulfillment, correctly showed “Đã xác nhận” and hid cancellation. This is stale UI, not an actual cancellation bypass or successful invalid mutation. Independent normal stale cancellation (Order AS-10) correctly rejected and did not mutate order. Actual screenshots saved locally but lost during VM reset, not falsely attributed as durable attachments. JSON includes observed state comparison and explicit reload checks.

## G02, G07, G08 actual live outcomes (transcript-derived because of VM reset)
Additional local suite was run to completion with real HTTP + browser. Hosted runtime reset afterward before its raw JSON/script upload. Table records exact observed tool output rather than claiming regenerated raw logs.
- Order AS-02: PASS. Staff created typed sale-ready product, shopper placed 200,000 VND order, current SKU price changed 120,000→180,000 (public read showed 180,000), exact purchase snapshot retained.
- Order AS-03: PASS. Archive/discontinue via ordinary admin product workflow: public detail 404, historical own order detail 200, same purchase snapshot.
- PRO-I01: PASS scoped auto discount — selected Mộc quote 2,951,000 VND vs unrelated Noma 2,560,000.
- G07-SCOPE-STACK: PASS sampled eligible subtotal, order coupon after automatic discount: eligible Mộc quote 200/2,663,900, unrelated purchase 409, mixed Mộc+Noma quote 200/5,143,900 (only eligible effect).
- G07-MINIMUM: PASS minimum 1 VND above eligible subtotal →409.
- G07-QAFUTURE and G07-QAEXPIRED: both PASS as business applicability tests; activate 200, quote 409. Checkout quote returns generic Vietnamese “Mã ưu đãi không còn áp dụng. Vui lòng kiểm tra lại.” Separate customer-facing reason classification, category scope and complete one-coupon UI flow still need exact verification; G07 overall PARTIAL.
- G07-NORMALIZE: PASS, whitespace/case-normalized coupon same 200, 2,663,900.
- PRO-I05: PASS, fixed discount larger than merchandise yields total 80,000 (delivery only), never negative.
- PRO-I07 value edit: NOT COMPLETE. Original used coupon order created; active promotion's Chỉnh sửa button disabled. Proper supported disable→edit→reactivate rerun planned but runtime reset. Prior release5 verified disable retains purchase snapshot, not current exact value-edit scenario.

## G10/G27 and counting
G10 last service slot BLOCKED: no exact known capacity fixture, did not fabricate via infrastructure or place excess orders. G27 local order confirmation PASS: actual own order UI downloaded JSON through receipt resource, document kind order_confirmation, currency VND, total 2,560,000, full snapshot equals accepted checkout and explicitly not tax invoice/refund proof. External provider/operational outage remains BLOCKED / conditional.

Observed: 20 new scenario/subcase assertions pass (9 exact Catalog BDD, 2 cross-interactive incl cancellation/confirmation, 9 commerce sample subcases excluding five session/option prerequisites); 1 verified stale-UI defect. Four remaining bulk BDD, G10, external provider/outage and value edit not verified. Scope limited to observed activation/purchase conditions; no denominator across SRS. No exact 100% claim.
