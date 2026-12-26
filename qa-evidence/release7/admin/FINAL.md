# Release7 independent admin QA — final
**Frozen commit:** 9cefccb1eaa3251e68354bf8a61ac97c62e0c1fd; tree b594589b8fcf5cdf963da4f96fe6073fd6e233f4. Canonical SRS/BDD and actual disposable synthetic UI/HTTP only. No source, implementation/dev tests, direct DB/cache or launcher internals read. No real messages/payment/shipping.

**All six R6 admin defects independently verified fixed**:
| BDD ID | Verdict | Exact observed |
|---|---|---|
| SC-GREEN-MODEL-002 | PASS | Explicit draft slug edit/rename preserves; duplicate 409 PRODUCT_SLUG_ALREADY_EXISTS. |
| SC-GREEN-MODEL-005 | PASS | Ordering + primary replacement; duplicate ProductImage UUID refused, both gallery GET readbacks prove one owner; distinct UUID reusing same asset path accepted. |
| SC-GREEN-MODEL-009 | PASS | UI Ngừng kinh doanh archives active; public list/detail absent; republish INVALID_PRODUCT_LIFECYCLE_TRANSITION; reserved slug PRODUCT_SLUG_ALREADY_EXISTS. |
| SC-GREEN-MODEL-010 | PASS | Last sale-ready Variant inactivation rejected 409 VARIANT_NOT_SALE_READY; still public. |
| SC-GREEN-MODEL-014 | PASS | Published slug edit refused PRODUCT_MODEL_NOT_DRAFT; unchanged slug. |
| SC-GREEN-MODEL-015 | PASS | Draft archive denied PRODUCT_MODEL_NOT_ACTIVE; draft remains. |
| SC-GREEN-MODEL-001 | PARTIAL | Normal API create explicit distinct id, name Grip Handle A, omitted slug now correctly returns grip-handle-a. Full aggregate ownership clause not independently graded in this specific scenario. |
| SC-GREEN-MODEL-008 | PASS | Actual fixed typed value with valid dimensions/gallery/default/current price, canonical publish 200 and real public listing. |
| SC-GREEN-MODEL-012 | PASS | Stale publish 409 STALE_PRODUCT_MODEL, winning revision/description preserved, still draft. |
| SC-GREEN-MODEL-013 | PASS | Normal DELETE of existing draft, active and archived refused exact INVALID_PRODUCT_LIFECYCLE_TRANSITION; all retain correct state/readability. Absent synthetic ID 404 PRODUCT_MODEL_NOT_FOUND. |
| SC-GREEN-VARIANT-001 | PASS | Ordered Color/Size and allowed values, duplicate VARIANT_DIMENSION_DUPLICATED; reorder normal dimensions preserves preview canonical combinations. |
| SC-GREEN-VARIANT-008 | PASS | Actual manual variant SKU assignment UI with padded uppercase creates inactive canonical abc-001, persisted after reload; duplicate on a distinct ProductModel 409 exact SKU_ALREADY_EXISTS; observed normal creation API with padded uppercase XYZ-002 yields persisted xyz-002. Existing-variant edit does not offer a SKU input; original accepted assignment is nevertheless supported in manual creation. |

Other actual regression checks: anonymous identity no named operator, signed-in admin/support separate name and role, support products forbidden; structured readiness 422 with all ordinary incomplete-draft blockers; mobile readiness visible; same-tab gallery then open SKU edit succeeds without stale. True stale publication remains blocked.

**G12 AFS-ADM-002/PART-001/QLT-001 targeted regression PASS**: real guest COD order GR-089D0D357513 delivered via staff; submitted two case intents on exact same purchased Mộc line, quantity 1, same neutral reason. Staff search list/detail showed distinct canonical part and quality labels, same order/product/qty; admin support-case HTTP confirmed distinct IDs and intent values, same line_id. Other broader G12 clauses not inferred.

Evidence artifacts: retest.py/json, aftersales.py/json, supplemental.py/json, sku-final.py/json. Supplemental intermediate SKU test falsely expected inactive variants in public-style aggregate variant list. Final separate fixture verified actual normal manual create response and persistent rendered SKU, global duplicate error; final result supersedes intermediate FAIL.

Unfinished exact prior scenarios remain honest: MODEL-004 full fixed Pack/normalized measurements/warranty workflow, MODEL-007 invalid Given normally prevented before authoring (not grade as pass), MODEL-016 explicit zero-price default precondition normally blocked, VARIANT-004 full active dimension allowed-value addition/reorder/removal, VARIANT-009 explicit readiness projection, MASTER-008 historical variant master assignment; other lanes handle delegated exact cases. No new reproducible defect in these scoped retest cases; **not 100% acceptance**. Admin Figma original rasters unavailable; visual comparison remains blocked.