# R10 current-build black-box Variant, Generation, Bulk and Pack QA

Candidate 93c9d53cd81ba9113e43922ea4b4cefa4a54a074. Canonical original Gherkin/SRS, prior independent QA observed ordinary UI/API, actual isolated GRIP runtime. Chromium and genuine HTTP; synthetic purchase only. No source, developer tests, DB/cache or launcher inspection. All these are R10 observations, not transferred former passes.

## Exact canonical acceptance

All **13 Variant** scenarios pass (001–013), plus **MASTER-008**:
- ordered dimensions and canonical invariance, missing/unexpected and inactive/invalid option errors, Active schema structure guard/add/reorder, normalized text and numeric duplicate 409, technical scope isolation, actual manual SKU normalization/global reserve, readiness separate from Active, default replacement guard, Pack fixed/dimensional reference identity, independent image order+one primary and foreign image denial, inactive historical commercial data + actual own-order read unchanged, public resolution removed and global SKU reserve.
- Master008 creates three kinds, deactivates used Material, stable model/variant history and normal UI, new reference exact inactive/wrong kind/missing errors, duplicate and immutable kind guards, swatch and Pack metadata, no operational-state projection.
See batch.py, cases-001-007.json, cases-008-013-master008.json.

**8/8 Generation** exact pass: 4 canonical preview no mutations, existing classification, 101 warning, 1001 hard rejection zero persist, exactly 2/6 selected Inactive, idempotent existing retry, valid+invalid mixed row independently persists valid then failed semantic, 499 current+2 hard reject atomically unchanged IDs. See generation.py, generation-verdicts.json.

**Bulk** 001,003,004 exact PASS:
- 001 3 selected actual UI price update 400000 all per-row updated and readback.
- 003 mixed default and valid other row: exact DEFAULT_VARIANT_NOT_SALE_READY and other item updated; after only last default remains, second normal batch gets exact VARIANT_NOT_SALE_READY; no rollback or loss of last active.
- 004 active Pack two assigned updated; stale pack selection after authorized deactivation yields both per-row MASTER_INACTIVE failures; wrong-kind same supported per-item API MASTER_KIND_MISMATCH; prior assignments unchanged.
- 002 actual exact two-item mixed price zero core PASS: eligible inactive variant updated to zero, last active default failed VARIANT_NOT_SALE_READY and original 120000 remains. UI per-item updated and failed displayed. The Given has only two items, no skipped item was present; no separate skipped category shown in actual UI. Conservative strict PARTIAL for unverified skipped result category, not a product failure assertion. Raw harness PASS represents the two-item assertions only.
See bulk.py, bulk-verdicts.json. BULK005 belongs to separate independent admin QA; not counted.

## Extra current Pack projection and historical snapshot regression

Two additional non-canonical regression tests **PASS** (pack.py, pack-verdicts.json).
- Three independent published synthetic products, fixed Pack, Pack Dimension, and explicit variant Pack assignment reference same active shared Master. Before rename each of three admin typed reads, public detail and explicit public resolution returned complete Pack Details name, UUID, quantity 4, selling unit box, base unit piece. After ordinary Master rename and quantity change to 6, all 9 actual current projections now show new name and qty6, same stable reference ID and selling/base units. All variant IDs/canonical/selection unchanged. Two separate actual synthetic COD orders purchased quantity 2 at 125000 per selling unit before and after rename. First order line contains historical Pack name+qty4; new line contains current Pack name+qty6; both retain independent purchase quantity 2 and same price/SKU. First order immutable on reread.
- Deactivate that shared Master. All three admin historical refs remain readable with latest metadata and same identity; normal new fixed and explicit pack assignments exact 422 MASTER_INACTIVE. Both previously placed own-order lines exactly unchanged, old name/qty4 vs new name/qty6.

**25 strict canonical PASS + 1 conservative PARTIAL** out of 26 assigned BDD, plus 2 supplemental Pack passes. No new confirmed product defect. No credentials, auth header or real customer details archived; order-line evidence synthetic only. No blanket SRS or Figma acceptance claim.
