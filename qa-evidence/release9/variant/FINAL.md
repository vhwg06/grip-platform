# R9 current-candidate independent black-box Variant and generation QA

Candidate f3d56fe12b33ee1894b72a0c5526f2099f9f7a05, actual isolated GRIP runtime. Canonical original SRS/Bdd 924e743, prior independent observed API contracts and QA-created scripts. No implementation/source, developer tests, DB/cache or launcher inspection. Browser and HTTP actual behavior; synthetic COD order only.

All 13 variant scenarios and MASTER-008 rerun on R9:
- VARIANT-001 PASS ordered two dimensions/options, display reorder same canonical set, duplicate dimension exact error.
- VARIANT-002/003 PASS 422 exact missing/unexpected, invalid/inactive value codes, no variants persisted.
- VARIANT-004 PASS active schema deletion/replacement/removal used value forbidden, adding/reordering allowed values succeeds, existing variant unchanged.
- VARIANT-005/006 PASS manual duplicate normalized text and equivalent length units exact 409 with no duplicate; reorder canonical set unchanged and client canonical field rejected.
- VARIANT-007 PASS technical length independent; stored/read 1200 mm technical with 300 mm selection; invalid scope exact.
- VARIANT-008 PASS actual operator manual SKU whitespace/case normalization, cross-product uniqueness exact.
- VARIANT-009 PASS active zero price not sale-ready in fresh readiness API/UI; positive price removes sale readiness blocker.
- VARIANT-010 PASS default inactivation exact DEFAULT_VARIANT_NOT_SALE_READY, explicit sale-ready replacement then prior default inactivation succeeds.
- VARIANT-011 PASS fixed Pack inherited, excluded from identity; permitted active Pack dimension and stable Master UUID; wrong kind/inactive selection rejected.
- VARIANT-012 PASS independent ordering/primary per variant; same product images allowed, dual-primary and other-product images exact rejection and unchanged gallery.
- VARIANT-013 PASS actual synthetic PDP → checkout → COD order of red variant; deactivation removes it from public options and resolve, preserves all SKU/price/Pack/selection and immutable own-order line, SKU reserve across products exact 409.
- MASTER-008 PASS three kinds, existing model and variant Material refs preserved after deactivation; new/inactive, wrong kind and missing exact errors; duplicate rejected, kind locked, swatch and unit/quantity fields preserved, no operational stock/pricing state on Master.
Evidence case bundles cases-001-007.json and cases-008-013-master008.json, batch.py.

Additional exact fresh R9 generation suite:
- GENERATION-001/002 PASS four Cartesian combinations classified and none persisted, later existing red/S distinguished from three new without duplicate.
- GENERATION-003 PASS 101 combinations 200 warning VARIANT_COMBINATION_WARNING and zero persisted.
- GENERATION-004 PASS 1001 combinations rejected 422 VARIANT_COMBINATION_LIMIT_EXCEEDED and zero persisted.
- GENERATION-005 PASS six possible, exactly two selected Inactive created, four remain new.
- GENERATION-006 PASS actual retry result existing, exact same variant persisted.
- GENERATION-007 PASS mixed valid/invalid request, valid new Inactive persists and invalid item exact MISSING_DIMENSION_VALUE failed, no rollback.
- GENERATION-008 PASS exact 499 persisted, next two selected rejected 422 VARIANT_COMBINATION_LIMIT_EXCEEDED, 499 remain with same IDs.
Evidence generation.py, generation-verdicts.json.

**22/22 delegated and additionally executed exact current-build BDD PASS.** No confirmed new product defect. This is scope-specific, no claim of complete product or pixel acceptance, and no prior-candidate PASS counted. No credentials, auth headers, or real customer data archived.
