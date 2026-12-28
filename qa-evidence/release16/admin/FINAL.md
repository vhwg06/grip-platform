# Independent R16 Catalog admin current acceptance — final

Exact frozen release `ded992fde9768f2d2f95fbea86906d7ed577a2f4`, tree `fc6ae7299c379927413aad6090df32ab73ad9677`. Standard isolated sandbox, actual browser and normal HTTP API, canonical R16 SRS and normative BDD only. All fixtures disposable synthetic catalog objects. QA-only independent prior harnesses rerun on exact R16; some synthetic labels retain older fixture names, but current execution/release evidence is R16. No app implementation/source/dev tests/DB/Redis/launcher internals/Figma read or real effects.

**24 master/model cases + BULK005**:
- Strict original canonical clauses: 22 Master/Model full observable PASS, MODEL007 PARTIAL because physical percentage nonpersistence not independently observable, MODEL016 BLOCKED because invalid persisted Given legitimately impossible. BULK005 full PASS. Total strict 23 PASS / 1 PARTIAL / 1 BLOCKED.
- **Owner-approved alternative acceptance criteria: 25/25 PASS**, including explicitly accepted observable/readiness and protective-guard interpretation for MODEL007/MODEL016 from Dec28 09:36 VN. No change to original normative BDD or prior R11 ledger. No forcing invalid state, and no claim of internal DB proof.

## Current case ledger
| Canonical ID | Strict original | Owner criterion | Current actual evidence |
|---|---|---|---|
| MASTER001 | PASS | PASS | Ordered classification-only hierarchy |
| MASTER002 | PASS | PASS | Historical public classification remains; inactive/missing new category semantic rejection |
| MASTER003 | PASS | PASS | Reference deletion denied and retained |
| MASTER004 | PASS | PASS | Five typed definitions, canonical length and type metadata |
| MASTER005 | PASS | PASS | Stable used enum code, display/order/swatch change, duplicate refusal |
| MASTER006 | PASS | PASS | Inactive/missing option semantic rejection, in-use delete denied, historical display |
| MASTER007 | PASS | PASS | Mutable display metadata, immutable used semantics, missing/inactive assignment refusal, historical value |
| MASTER008 | PASS | PASS | Typed material/finish/Pack reference kinds, actual fixed and variant historical reference preserved; inactive/wrong/missing errors, uniqueness, immutable kind |
| MODEL001 | PASS | PASS | New normalized unique Draft slug and aggregate category/content/dim/gallery/default/variant ownership |
| MODEL002 | PASS | PASS | Explicit Draft slug edit and rename stable, duplicate PRODUCT_SLUG_ALREADY_EXISTS |
| MODEL003 | PASS | PASS | Conflicting fixed versus dimension and technical scope ATTRIBUTE_SCOPE_CONFLICT |
| MODEL004 | PASS | PASS | 12/12 current warranty/description/typed Pack/measure and public boundary claims detailed below |
| MODEL005 | PASS | PASS | Gallery primary/order, same media asset reuse allowed but entity UUID ownership enforced |
| MODEL006 | PASS | PASS | Ready positive variant + primary, no explicit default => PRODUCT_NOT_PUBLISHABLE / DEFAULT_VARIANT_REQUIRED |
| MODEL007 | PARTIAL | PASS | Normal explicit-slug blank-name Draft, deactivation of formerly active category, all structured blockers, 422 and private unchanged Draft, visible derived counts recalculate/mobile, no exposed persisted percentage; physical storage not independently observable under black-box restriction |
| MODEL008 | PASS | PASS | Complete typed/fixed/gallery/active/default fixture publish and public visibility |
| MODEL009 | PASS | PASS | Ordinary UI terminal archive, public list/detail absent, republish and duplicate archived slug denied |
| MODEL010 | PASS | PASS | Last sale-ready variant deactivation blocked VARIANT_NOT_SALE_READY, public unchanged |
| MODEL011 | PASS | PASS | Active last primary deletion denied MISSING_PRIMARY_MEDIA |
| MODEL012 | PASS | PASS | Stale ProductModel revision 409 STALE_PRODUCT_MODEL, prior edit/Draft unchanged |
| MODEL013 | PASS | PASS | Draft/Active/Archived delete denied INVALID_PRODUCT_LIFECYCLE_TRANSITION, absent PRODUCT_MODEL_NOT_FOUND, lifecycle/readability retained |
| MODEL014 | PASS | PASS | Active slug edit PRODUCT_MODEL_NOT_DRAFT |
| MODEL015 | PASS | PASS | Draft archive PRODUCT_MODEL_NOT_ACTIVE |
| MODEL016 | BLOCKED / protective | PASS | Original Given already persisted zero-price explicit default unreachable. Normal typed UI-observed API and legacy UI reject initial invalid default assignment, devaluation to zero and typed inactivation at 409 DEFAULT_VARIANT_NOT_SALE_READY, unchanged state; valid positive default accepted. Owner explicitly accepts early guard alternative. No unsafe Given forced. |
| BULK005 | PASS | PASS | Actual mixed row-specific media semantic rejection and unchanged failed row, details below |

## G51 / MODEL004 actual 12/12
Optional summary omission null; exact UI Draft saves description and Vietnamese warranty summary; typed fixed Pack and measurement coexist; 200mm and 20cm same canonical `{mm:200}`; incompatible kg 422 INVALID_LENGTH_UNIT unchanged; authorized actual preview shows summary, anonymous private Draft 404; ordinary readiness 8/8 and explicit confirmation publish; public PDP warranty disclosure and API model.warranty_summary exact. Real stock-only 4→2 leaves all authored summary, description/fixed/dimensions/gallery/default/identity/canonical SKU unchanged. Public list/detail/resolve contain no operational fields for stock, inventory, warehouse, order/purchase limit/warranty claims. Normal UI optional clear nulls admin/public, removes old visible summary and retains description. Evidence: warranty-r16.py, warranty-result.json, warranty-surface.json.

## BULK005 actual exact
Real UI three distinct per-row sets of ordered images and primary. Versioned ordinary bulk command on wholly synthetic owned fixture gives updated / failed INVALID_VARIANT_MEDIA_ASSIGNMENT / updated; middle attempted image reference belongs to separate synthetic product model, not external target. Subsequent real UI inspector browser GETs all three arrays equal expected: two valid updated primary/order, middle prior unchanged. Old stale revision returns 409 STALE_PRODUCT_MODEL. The old harness expected variant ID in GET body (PARTIAL helper label); explicit offline interpretation against actual observed GET path proves exact 3/3 equality in bulk-r16-verified.json. No new product interaction needed. 320/390/768/1440 document==viewport, row controls bounded, Tab to named image checkbox. No confirmed new product defect.

Supporting current artifacts: retest.py/result; master-r16.py/result; model-extra.py/result; priority.py/result; legacy-default.py/result; bulk-r16.py/verified. Earlier preliminary PARTIAL subchecks (MODEL001, MODEL013, MASTER008, legacy discovery, bulk readback parser) are combined with actual current completed checks to support per-ID final verdict, not prior release evidence.

No universal whole-release or pixel-identical Figma acceptance inferred.