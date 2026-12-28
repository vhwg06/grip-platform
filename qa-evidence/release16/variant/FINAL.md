# R16 actual independent Catalog Variant / Generation / Bulk QA

Frozen candidate ded992fde9768f2d2f95fbea86906d7ed577a2f4, tree fc6ae7299c379927413aad6090df32ab73ad9677. Original pinned SRS/Bdd and prior QA-observed ordinary supported UI/API. Isolated disposable local synthetic catalog fixture, actual Chromium admin and public HTTP. No checkout/order/payment/shipment or external real action; no implementation source, developer tests, DB/cache or launcher inspection. All verdicts direct same R16 candidate, not inherited previous release passes.

## Variant

**001–012 PASS**, exact:
- ordered dimensions and allowed values, canonical set stable across order and exact duplicate definition;
- missing/unexpected, invalid outside allowed and inactive option exact errors, no writes;
- Active dimension structure and used value locked; new allowed value and display reorder preserves identity;
- text whitespace/case normalized duplicate, numerical equivalent unit canonical duplicate and reorder, no client-defined canonical override;
- technical HandleLength separate from selected Size, bad scope refused;
- actual operator manual SKU whitespace/case canonical normalization and global reserve;
- zero price Active but not sale-ready, valid positive price removes readiness issue;
- default inactivation guard and approved explicit replacement;
- active fixed Pack inherited, dimensional Pack stable Master UUID across rename, wrong/inactive references denied;
- independent Variant gallery ordering/primary and explicit dual-primary/cross-product image refusal unchanged.

**013 PARTIAL (only historical order clause unverified).** Actual fresh published product with two variants and fixed Pack. Nondefault red variant inactivation 200 preserves exact SKU, price, Pack and detailed stable reference metadata, selection and canonical/variant ID. Its public option and variant disappear; exact resolver returned selected red SKU before and null after. New distinct product case-equivalent SKU rejected 409 SKU_ALREADY_EXISTS. No independently permitted existing historical order for this newly generated fixture, and no new checkout/order attempted. Prior independently tested R11 historical purchase clause is separate older evidence and not claimed current. Evidence batch.py, cases-001-007.json and cases-008-013.json.

## Generation

**001–008 PASS**, exact 4 Cartesian preview no persistence and existing classification, 101 warning, 1001 hard limit exact code/no persist, subset 2 of 6 Inactive, retry existing idempotent, mixed valid/invalid per-row independent no rollback, 499 persisted plus two new rejected and same 499 IDs. Evidence generation.py and generation-results.json.

## Bulk

**001–004 PASS**, actual Chromium operator actions:
- 001 three selected rows price400000 all updated and persisted.
- 002 mixed zero price: inactive valid item 200 and price zero, active last default failed 409 VARIANT_NOT_SALE_READY and price remains. Actual rendered separate headings Đã cập nhật (1), Bỏ qua (0), Thất bại (1) with exact item rows. Empty skipped category visible under exact two-item Given; no nonempty trigger asserted.
- 003 active default vs another valid: exact default guard mixed and successful other row independent; last-sale-ready second batch exact VARIANT_NOT_SALE_READY, retained.
- 004 valid two selected active Pack assignments, stale selected Pack deactivated before submit both per-row MASTER_INACTIVE; wrong kind same normal per-item API MASTER_KIND_MISMATCH; prior valid assignments remain.
Evidence bulk.py and bulk-results.json. BULK005 separate admin owner, not counted.

**24 strict PASS, 1 PARTIAL** across 25 assigned canonical scenarios; no confirmed new product defect. No blanket SRS/Figma signoff, no secrets or real customer data archived.
