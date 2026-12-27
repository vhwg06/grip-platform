# Independent R11 admin black-box QA final

Frozen release `a26d27a558f338d0ff183c30c9e1de257328d463`; isolated product actual browser + HTTP API. Canonical SRS and normative Gherkin only; reused our own previous independent QA harnesses with the exact current release and evidence paths. No application implementation, source, developer tests, runtime internals, DB/Redis, or production effects. All mutations were against disposable synthetic objects using actual observed ordinary staff interfaces. The evidence below verifies the **observable** product, not internal persistence/architecture or visual equivalence to unavailable original Figma assets.

## G51 / SC-GREEN-MODEL-004 — PASS (12/12 observable checks)
Actual ordinary new Draft category active, omitted optional warranty null, author UI saves exact description and "QA bảo hành 24 tháng cho cấu kiện sản phẩm." Normal UI PUT 200 and staff GET reflect exact values. Own typed fixed Pack reference remains alongside summary and measurements. Actual 200 mm and 20 cm both canonical {mm:200}; incompatible kg returns 422 INVALID_LENGTH_UNIT and the previous values remain identical. Authorized preview displays exact authored text; anonymous draft public GET 404. Normal reload and readiness refresh show 8/8; ordinary UI publish and explicit confirm returns 200 published. Public PDP exact warranty disclosure opened and shows text; public API model.warranty_summary exact. Stock-only 4→2 retains author description, warranty, fixed content, dimensions, gallery, default, identity and canonical variant/SKU. Actual public list/detail/resolve have no operational keys for stock, inventory, warehouse, orders, purchase limits or warranty claims; admin exposes commercial projection separately. Normal UI clear summary→null, public model summary null, prior text absent, description retained. Initial public observation clicked an aftersales navigation link by mistake and was corrected via actual warranty disclosure; verified rerun 12/12 PASS. First stale workspace view resolved by legitimate reload and "Kiểm tra lại", not bypass. Evidence `warranty-r11-verified.py`, `warranty-r11-result.json`, `warranty-r11-surface.json`. Earlier unsuccessful QA selector/probe is preserved historically, superseded by confirmed run.

## Exact current canonical docket
| Scenario | R11 verdict | Observable evidence |
|---|---|---|
| MASTER001 | PASS | hierarchical classification/order |
| MASTER002 | PASS | inactive category historical active product public; inactive/missing new reference errors |
| MASTER003 | PASS | category delete denied, retained |
| MASTER004 | PASS | five typed definitions, canonical length and type-specific metadata |
| MASTER005 | PASS | stable used enum code, mutable display/order/swatch, duplicate denied |
| MASTER006 | PASS | inactive/missing enum assignment semantic rejection, referenced delete denied, historical retained |
| MASTER007 | PASS | metadata update, immutable definition semantics; missing/inactive refusal and historical display |
| MASTER008 | PASS | material/finish/Pack kinds, ordinary fixed and variant historical references, semantic wrong/inactive/missing rejection and stable kinds; complete `model-extra-result.json` supersedes earlier partial subcheck |
| MODEL001 | PASS | omitted normalized slug, duplicate denial, own category/content/dimensions/gallery/variant/default; `model-extra-result.json` completes earlier partial |
| MODEL002 | PASS | Draft slug update, rename preserves slug, duplicate PRODUCT_SLUG_ALREADY_EXISTS |
| MODEL003 | PASS | fixed versus dimension/technical scope conflict exact ATTRIBUTE_SCOPE_CONFLICT |
| MODEL004 | PASS | exact G51 typed content/warranty authoring/measurements/operational projection as described above |
| MODEL005 | PASS | primary/order media, same asset can be reused but ProductImage entity UUID cannot be shared between ProductModels |
| MODEL006 | PASS | positive ready variant and primary but no explicit default => PRODUCT_NOT_PUBLISHABLE / DEFAULT_VARIANT_REQUIRED |
| MODEL007 | PASS (observable contract only) | ordinary explicit-slug blank-name Draft, category then deactivated; all structured mandatory blockers; 422 and unchanged private Draft; mobile and recalculated readiness counts; physical persistence of derived projection not independently observable without forbidden implementation/storage inspection |
| MODEL008 | PASS | complete typed fixed/gallery/active/default fixture, legitimate publish and public visibility |
| MODEL009 | PASS | terminal archive via ordinary UI, no public list/detail, republish rejected, archived slug cannot be reused |
| MODEL010 | PASS | last ready variant deactivation denied VARIANT_NOT_SALE_READY, unchanged public |
| MODEL011 | PASS | active last primary removal denied MISSING_PRIMARY_MEDIA |
| MODEL012 | PASS | real stale revision publish denied STALE_PRODUCT_MODEL, prior edit and Draft unchanged |
| MODEL013 | PASS | Draft, Active, Archived delete all refused with INVALID_PRODUCT_LIFECYCLE_TRANSITION; absent PRODUCT_MODEL_NOT_FOUND and lifecycle/readability retained; combined actual retest + model-extra evidence |
| MODEL014 | PASS | Active slug edit rejects PRODUCT_MODEL_NOT_DRAFT |
| MODEL015 | PASS | Draft direct archive rejects PRODUCT_MODEL_NOT_ACTIVE |
| MODEL016 | BLOCKED / protective | Given requires already persisted invalid zero-price explicit default; ordinary current typed and legacy UI/API refuse initial assignment and later devaluation/inactivation 409 DEFAULT_VARIANT_NOT_SALE_READY, unchanged state; valid positive default works. Never force invalid Given. No full scenario PASS claimed. |

24 master/model cases: 23 observable PASS (MODEL007 qualified), 1 protective BLOCKED. Other current regression identity (anonymous, actual staff name, correct support role), same-tab gallery→SKU accepted, mobile blockers PASS. See `retest-result.json`, `master-result.json`, `model-extra-result.json`, `priority-result.json`, `legacy-default-result.json` and associated QA-only scripts.

## BULK005 — PASS
Actual UI initial three row-specific image sets (each distinct assignment order/primary), long SKU controls. Ordinary versioned bulk-media command with two valid changed row sets and middle invalid image association to a separate wholly synthetic ProductModel. Both valid item results updated, invalid row returned INVALID_VARIANT_MEDIA_ASSIGNMENT. Browser reloaded actual media inspector for each row and captured three GET responses. Compare expected two new arrays + retained middle initial array to exact observed arrays by actual request path: all three equal. Stale version rejected 409 STALE_PRODUCT_MODEL. Initial helper reported PARTIAL because it incorrectly expected variant_id in response rather than GET path, corrected verification on same raw captured responses without new action; preserved original trace and explicit equality in `bulk-r11-verified.json`. Widths 320/390/768/1440 equal inner/document scroll width, no out-of-bounds row controls and Tab into named image focus. No new confirmed product defects in this scoped R11 test.

No complete release acceptance claim: R11 other lanes own remaining canonical generation/bulk/variant, SRS and Figma coverage; full Figma assets unavailable.