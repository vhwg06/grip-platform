# Catalog residual SRS disposition and R9 developer verification

**Scope:** R8 independent Catalog residuals MODEL007, MODEL016, BULK005; this is developer evidence, not independent QA. Frozen R8 base `c77dfa8019f375379ccb747024e72a135740a651`. Backend repair verified and pushed as `391c24b70a97729c6196d8d8b3129888af6a18af`; this checkpoint adds the UI changes, browser regression and assessment.

## Canonical sources

Original private spec repository `vhwg06/grip-store`, pinned commit `924e743193d7d2b0eb4e9253d05fc4c4542243db`:
- `test/modules/catalog/product-model/behavior.feature`, blob `4af59125ed964a0856b6455053806924f22d3e15`, SC-GREEN-MODEL-007 and SC-GREEN-MODEL-016.
- `test/modules/catalog/bulk-variant/behavior.feature`, blob `de3656b7d6ed42d321348e8a1ea27d30cc9c057f`, SC-GREEN-BULK-005.
- Verbatim local SRS snapshot `docs/srs/catalog/srs_001_product.md`, sections 7, 8, 16–19, 21, 23–25, BR-010, BR-012, BR-014.

## Scenario dispositions

| Scenario | Original requirement and safe resolution | Developer outcome; independent QA still required |
|---|---|---|
| MODEL007 | SRS §8 requires a nonblank name for publication rather than all Draft persistence; §19 requires structured readiness. A normal private nameless Draft can have explicit unique slug and a real active category, then normal category deactivation creates the invalid-category blocker without accepting a bogus reference. R8 rejected blank Draft name and prevented full readiness setup. R9 allows this Draft, preserves strict category assignment and slug validation, prevents nameless published edits, and runs readiness in transactional publish before transition. | Live API: all four canonical blockers MISSING_NAME, INVALID_CATEGORY, MISSING_PRIMARY_MEDIA, NO_SALE_READY_VARIANT (also legitimate missing Default), with six structured fields and counts; exact PRODUCT_NOT_PUBLISHABLE HTTP 422, unchanged Draft/revision, no public detail; anonymous read 404. Browser normal create and actionable blockers confirmed, no invalid publish action. |
| MODEL016 | Exact Given asks for Draft with non-positive Default selling amount. SRS §17 requires any assigned Default be sale-ready and prohibits making it non-ready without a sale-ready replacement in the same command. §18 defines positivity and active status; §19 publication generic PRODUCT_NOT_PUBLISHABLE envelope carries detailed blockers. This is a contradictory Given in a clean valid domain, not a valid fixture. R8 had two unintended authoring paths allowing it (legacy generic create/update and typed Draft devalue with omitted default ID). R9 closes both. Never inject invalid DB or remove the guard to force the Given. | Live API: zero-price Default initial assignment and later Draft devalue/inactivation rejected with DEFAULT_VARIANT_NOT_SALE_READY, persisted state unchanged, including legacy input. Rust defensive unit test verifies that if invalid persisted facts ever arise, projection produces exact structured DEFAULT_VARIANT_NOT_SALE_READY and not-ready. **Exact Gherkin MODEL016 remains BLOCKED by contradiction**, awaiting canonical author disposition of Given and envelope semantics; no independent pass is asserted. |
| BULK005 | §7/BR-014 and exact Gherkin require independent valid/foreign/valid outcomes in one semantic batch; R8 shared same-model picker and sequential single-row requests couldn't represent distinct per-row assignments. New staff-only POST `/admin/products/:id/typed-variants/bulk-media` accepts aggregate media revision plus item list with variant IDs and ordered image assignments. Single locked aggregate, validate each row before writes; valid rows retained, failed foreign/invalid/duplicate row untouched with INVALID_VARIANT_MEDIA_ASSIGNMENT; full stale version fails with STALE_PRODUCT_MODEL and no writes. UI keeps same-model picker, shared defaults and optional independent per-row selections, explicit primary and order; no foreign choice or data mutation. | Live API exact valid/foreign/valid batch results updated/failed/updated, ordered valid rows, failed existing row unchanged, stale CAS and anonymous denial. Browser ordinary legitimate per-row different ordered assignments in one actual POST verified persisted from GET. No forced foreign selection through UI. |

## Actual R9 developer evidence

Synchronized Rust API SHA256 `a9fe7015b6993e29fb0daf435dffcf6d43915c0fa1c0eff78645af4df0ddf174`; fresh disposable localhost PostgreSQL/Redis service, live Vite and actual Chromium. Rust test log 23 passed including `catalog_refs::defensive_readiness_tests::existing_invalid_default_is_a_structured_publication_blocker`; Svelte check 0 errors and 0 warnings.

`backend/tests/catalog_residual_acceptance.py`, actual exit 0:
```
PASS MODEL007 legitimate private Draft, category deactivation, full structured readiness and transactional rejection
PASS MODEL016 preventive default guards on typed and legacy Draft create/update; exact invalid Given remains contradictory
PASS BULK005 one versioned valid/foreign/valid semantic batch, ordering, unaffected rejected row, stale rollback and anonymous denial
```

`frontend/tests/admin-catalog-residual-browser.cjs`, actual exit 0:
```
PASS ordinary UI nameless private Draft with explicit slug/category, actionable full readiness, safe per-row ordered media batch with independent assignments, 1440/390
```

No QA evidence modified, no visual comparator or Figma pixel-equivalence claim. MODEL007 and BULK005 are now independently retestable through ordinary supported public/staff routes; MODEL016 exact Given is not adjudicated as passing.
