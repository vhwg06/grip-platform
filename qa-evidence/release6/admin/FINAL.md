# Release6 administrative independent black-box QA
**Candidate:** acf89a0fc854db565cd49e562d9ab06cfadf5f53. Canonical original SRS and 924e743 BDD only, actual owner-provided disposable instance, Chromium 1440x1000; real authenticated admin API and UI. No implementation/repository source, developer tests, launcher internals, DB/cache inspected. Synthetic fixtures only. Original reference rasters for these admin screens unavailable: pixel matching blocked.

**Result: not fully accepted.** Per-ID dispositions below supersede intermediate harness assertions; direct API business errors preserved exactly. No full score projected from partials. Each batch is a separate clean instance, actual HTTP response trace condensed only to remove repetitive collection GETs. Distinguish normal UI/API and domain-level error label; no claim of data loss when semantic error mismatch alone. Other QA lane assigned generation/bulk; nine Variant IDs reassigned by coordinator, not counted here.

| Original BDD ID | Final result | Observed evidence |
|---|---|---|
| MASTER-001 | PASS | Root+child category position 11/12 with parent relation, no product-rule fields; batch1. |
| MASTER-002 | PASS | Active product remains public after category deactivation. New inactive and missing category assignment refused CATEGORY_INACTIVE/CATEGORY_NOT_FOUND; batch2. |
| MASTER-003 | PASS | Synthetic category delete 409 REFERENCE_DELETE_NOT_SUPPORTED, existing remains readable; batch1. |
| MASTER-004 | PASS | Five typed definitions, length family/mm, Boolean no unit/target, enum stable option ID, material target; batch4. |
| MASTER-005 | PASS | Used option display/position/swatch changed, code retained; duplicate and used code rename denied; batch5. |
| MASTER-006 | PASS | Used option disabled; new inactive/missing assignment exact semantic codes; deletion ATTRIBUTE_OPTION_IN_USE; historical renamed option still rendered; batch5. |
| MASTER-007 | PASS | Used definition allowed display metadata update; semantic change exact immutable error; missing/inactive new assignment denied semantic codes, historical fixed value stays visible; batch5. |
| MASTER-008 | PARTIAL | All three kinds, Pack selling/base unit/qty and Finish swatch, fixed Material assignment survives deactivation, new inactive/wrong kind/missing explicit errors, duplicate name refused, immutable Master kind. Variant history and full no-operational-state assertion not completed; batch5. |
| MODEL-001 | PARTIAL | Exact shopper-facing UI draft name Grip Handle A blank slug produced grip-handle-a. Ordinary API supplied id qa-r6-auto, name Grip Handle A, omitted slug gives slug qa-r6-auto not name-derived slug as SRS §9; separate API normalization defect/ambiguity. Full aggregate ownership assertion incomplete; batch2/6. |
| MODEL-002 | FAIL | Draft slug edit persisted and rename did not alter it, duplicate denied but 409 generic “Bản ghi đã tồn tại.” instead of PRODUCT_SLUG_ALREADY_EXISTS; batch1. |
| MODEL-003 | PASS | Initialized typed workspace with fixed Material; both Dimension and technical scope attempt exact ATTRIBUTE_SCOPE_CONFLICT; original fixed value still shown; batch6. |
| MODEL-004 | PARTIAL | Description and typed fixed content UI exercised, not complete fixed Pack, canonical equivalent measurement and warranty summary/no-operational-state assertions; batch6. |
| MODEL-005 | FAIL | Order/primary replacement worked; two distinct synthetic product galleries both accepted same ProductImage entity UUID and GET both returned persisted same UUID. Asset path reuse isn't issue; entity ownership is. batch2/4/5. |
| MODEL-006 | PASS | Draft primary + sale-ready variant without default, normal publish 422 PRODUCT_NOT_PUBLISHABLE issues DEFAULT_VARIANT_REQUIRED; draft remains; batch2. |
| MODEL-007 | BLOCKED | Exact Given (invalid name & Category) cannot be set via normal authoring, edit returns 422. R6 valid incomplete draft UI still shows readiness 5/8, blockers; not full normative 4 blocker plus nonpersistence assertion. No DB mutation; batch1. |
| MODEL-008 | PARTIAL | Valid photo, dimensions, positive selling SKU + explicit default, publication 200 and public listing. Fixed values and transaction freshness were not fully combined in same exact fixture; batch2. |
| MODEL-009 | FAIL | UI Ngừng kinh doanh sends status archived, terminal product hidden list and detail. Republish denied generic 409 instead of INVALID_PRODUCT_LIFECYCLE_TRANSITION; reserved slug denied generic 409 instead of PRODUCT_SLUG_ALREADY_EXISTS; batch3. |
| MODEL-010 | FAIL (semantic mismatch) | Last sale-ready variant was also default. Inactivation denied 409 DEFAULT_VARIANT_NOT_SALE_READY rather than required exact VARIANT_NOT_SALE_READY; remains public. Intermediate harness substring matched and incorrectly marked pass; exact final verdict reflects required code. batch2. |
| MODEL-011 | PASS | Removing last primary on Active returns exact MISSING_PRIMARY_MEDIA 409, model still public; batch2. |
| MODEL-012 | PASS | True stale revision after competing edit 409 STALE_PRODUCT_MODEL, no additional mutation, stays draft; batch2. |
| MODEL-013 | BLOCKED/PARTIAL | DELETE existing draft and nonexistent record both refused with generic lifecycle message; normal UI uses PUT to archive, not DELETE. Canonical delete vs discontinue entrypoint not established across all states; do not infer hard deletion flaw. Existing draft remains. batch1. |
| MODEL-014 | FAIL | Published slug edit prevented with PRODUCT_SLUG_LOCKED not required PRODUCT_MODEL_NOT_DRAFT; batch2. |
| MODEL-015 | FAIL | Observed normal lifecycle API archived transition from draft refused 409 generic “Chuyển trạng thái sản phẩm không hợp lệ.” rather than PRODUCT_MODEL_NOT_ACTIVE; draft remains; batch4. |
| MODEL-016 | BLOCKED | Draft explicit zero-price default cannot be constructed via normal editing: earlier assignment 409 DEFAULT_VARIANT_NOT_SALE_READY; protective behavior, no grade for exact later publication Given; batch3. |
| VARIANT-001 | PARTIAL | Ordered Color/Size allowed values created, duplicate dimension exact VARIANT_DIMENSION_DUPLICATED; display reordering identity independence not fully tested; batch2. |
| VARIANT-002 | DELEGATED | Coordinator moved to another QA; no pass inferred. |
| VARIANT-003 | DELEGATED | Coordinator moved to another QA. |
| VARIANT-004 | PARTIAL | Active dimension deletion refused exact VARIANT_DIMENSION_LOCKED; allowed-value adding/reordering/removal clauses not fully tested; batch2. |
| VARIANT-005 | DELEGATED | Coordinator moved to another QA. |
| VARIANT-006 | DELEGATED | Coordinator moved to another QA. |
| VARIANT-007 | DELEGATED | Coordinator moved to another QA. |
| VARIANT-008 | DELEGATED | Coordinator moved to another QA. |
| VARIANT-009 | PARTIAL | Active zero price accepted, later positive price 200, missing default blocks publication; explicit sale-ready projection initial and after not independently exact; batch2. |
| VARIANT-010 | PASS | Two active sale-ready variants; first default cannot deactivate exact DEFAULT_VARIANT_NOT_SALE_READY. Reassign default second, first inactivates 200. Canonical admin default now second; batch3. |
| VARIANT-011 | DELEGATED | Coordinator moved to another QA. |
| VARIANT-012 | DELEGATED | Coordinator moved to another QA. |
| VARIANT-013 | DELEGATED | Coordinator moved to another QA. |

## G24 owner-authorized synthetic account administration
ACC-ADM-CUS-002 customer profile, account state, contact and saved address section visible, operator changes permitted display name persists after reload (CUS-004). CUS-005 observed confirmation states customer sessions may expire; disable updates state to Đã vô hiệu hóa, re-enable then canonical refresh again Hoạt động and valid disable action. Actual existing customer login/session consequence not independently rechecked in this lane; linked historical Order projection not tested by admin lane, shared with Account QA. Therefore G24 remains partial here. Batch3 trace.

## Confirmed defects with exact replay
- P2 BR-011 / MODEL-005 media entity ownership: create distinct drafts, PUT each normal gallery endpoint with identical new ProductImage UUID and same allowed existing asset path. Both 200. GET each independent gallery returns HTTP200 and same persisted UUID 31a443f4-f216-4bb9-af5c-043f64e165ec, both revision1 (batch5). Expected unique ProductImage ownership; reuse of the underlying file path alone not considered a problem.
- P2 BR-004/018 semantic failures on normal product operations: MODEL-002,009,014,015 exact codes above. Behavior safely blocked but required machine-stable contract mismatches. MODEL-010 exact precedence code mismatch likewise does not imply invalid public catalog.
- MODEL-001 API normalization difference requires coordinator disposition of explicit ID/slug contract; UI blank slug does correctly normalize name. No claim UI creation broken.

No assertion of universal 100% SRS/Figma. All screenshots only QA-generated actual product synthetic fixtures, no login secret or real customer data. Scripts and condensed JSON preserved as batch*.py and evidence-batch*.json.
