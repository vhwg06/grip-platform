# Current-build R8 independent black-box Variant acceptance

Candidate c77dfa8019f375379ccb747024e72a135740a651, tree caabac7e3790442d0ba5cda558d1a6a2f7bc450a. Original canonical BDD variant and master-data (924e743), independent previous-QA observed contracts, isolated actual GRIP runtime. Admin Chromium and public storefront, actual HTTP, synthetic purchase only. No implementation/source, developer tests, direct DB/cache or launcher read. All verdicts below come from this R8 candidate, not transferred R6/R7.

| ID | Result and exact evidence |
|---|---|
| VARIANT-001 | PASS ordered two dimensions and allowed values; reorder preserves sorted canonicals, exact duplicate dimension error. |
| VARIANT-002 | PASS manual command returns 422 MISSING_DIMENSION_VALUE and UNEXPECTED_DIMENSION_VALUE, zero persist. |
| VARIANT-003 | PASS excluded XL and deactivated L 422 INVALID_DIMENSION_VALUE / ATTRIBUTE_OPTION_INACTIVE, zero persist. |
| VARIANT-004 | PASS published active Color schema: removing/replacing dimension locked; valid red add and reordered display persist, original identity unchanged; used black removal exact lock. |
| VARIANT-005 | PASS direct manual create padded/case text equivalent returns exact 409 DUPLICATE_VARIANT_COMBINATION; one variant unchanged. |
| VARIANT-006 | PASS display dimension/allowed reorder preserves identity set; 200 mm/20 cm same normalized selection direct create duplicate 409; supplied client canonical field rejected, canonical unchanged. |
| VARIANT-007 | PASS technical HandleLength 1200 mm stored/read separate from 300 mm selected Size; canonical/options unchanged; invalid technical scope 422 exact code. |
| VARIANT-008 | PASS real operator UI manually creates SKU " ABC-001 " persisted as abc-001; distinct model manual SKU case equivalent denied 409 SKU_ALREADY_EXISTS. |
| VARIANT-009 | PASS valid active variant with zero price appears active but UI and readiness GET indicate NO_SALE_READY_VARIANT; positive price 99,000 removes sole sale-readiness blocker. Default still required. |
| VARIANT-010 | PASS two active sale-ready variants, default inactivation blocked with 409 DEFAULT_VARIANT_NOT_SALE_READY; assigning replacement succeeds then old default inactivation 200. |
| VARIANT-011 | PASS fixed Pack inherited before creation, excluded from combination; Pack dimension uses correct active Master; canonical stable Master UUID across rename; wrong kind and inactive references rejected. |
| VARIANT-012 | PASS shared product image with independent opposite gallery ordering, primary flags. Invalid dual-primary and different-product image assignment each 422 INVALID_VARIANT_MEDIA_ASSIGNMENT; saved galleries unchanged. |
| VARIANT-013 | PASS actual synthetic COD purchase of non-default red variant. Inactivation preserves SKU, Pack, price, selection, canonical and existing order line (identical before/after). Public active options omit red, resolve before correct SKU and after null; reserve case-equivalent SKU across other model exact 409. |
| MASTER-008 | PASS all three Master kinds, used Material deactivation; historical fixed ProductModel and Variant refs readable and unchanged. New same inactive assignment rejected exact MASTER_INACTIVE, wrong kind and missing ref exact semantic codes. Duplicate name denied, kind immutable; Finish swatch and Pack quantity/selling/base units persist, no operational stock/pricing projection. |

Evidence: cases-001-007.json, cases-008-012.json, cases-013-master008.json; scripts batch.py and batch2.py. Batch1's 013 attempted literal case-equivalent SKU copied from R7 rather than R8 and MASTER008 collided with another synthetic Material name; these were fixture/harness errors, not product failures. Corrected clean batch2 verifies both entire Given/When/Then; only targeted final verdicts retained. No credentials, auth headers, or real customer data in archived evidence.

**13/13 exact Variant cases PASS; 1/1 additional exact Master case PASS. No new confirmed product defect.** Scope is exclusively these 14 BDD cases; no blanket declaration of 100% product or Figma acceptance.
