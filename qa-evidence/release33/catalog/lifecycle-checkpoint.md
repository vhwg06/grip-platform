# R33 current Catalog lifecycle/checkpoint

Exact frozen c92b00ed38fce00a33f18613f05e64d621698e65. Actual ordinary isolated fake Catalog workflows, no hard-delete commands, real production/outbound or implementation/infrastructure reads.

- MODEL002 PASS: explicit Draft slug update, rename retains it, duplicate exact PRODUCT_SLUG_ALREADY_EXISTS.
- MODEL005 PASS: saved two-image order, exactly one primary; reorder/reassign primary clears old. Distinct ProductImage identity cannot belong to second synthetic model, original retained and second absent; same asset path under a separate new image identity allowed.
- MODEL008 PASS: actual complete Draft with Category, fixed text, dimensions, primary media, positive sale-ready SKU and explicit default; ordinary activation success and public Catalog read. Same-tab normal gallery then SKU Save without stale also passed.
- MODEL009 PASS: actual Active normal workspace discontinue confirm → terminal archived, public list and guest detail absent, exact republish INVALID_PRODUCT_LIFECYCLE_TRANSITION; retained slug reserved exact PRODUCT_SLUG_ALREADY_EXISTS.
- MODEL010 PASS: exact VARIANT_NOT_SALE_READY when normal sole sale-ready active SKU inactivation attempted; product remains public.
- MODEL012 current semantic PASS: actual previous revision5, next successful edit revision6, stale publish exact STALE_PRODUCT_MODEL 409, remains Draft revision6. Canonical example literal 4→5 to be verified supplemental before final strict ledger.
- MODEL014 PASS: Active slug edit exact PRODUCT_MODEL_NOT_DRAFT, stored slug retained.
- MODEL015 PASS: Draft discontinue exact PRODUCT_MODEL_NOT_ACTIVE, stays Draft.
- MODEL013 Draft/Active/Discontinued no hard-delete request permitted, exact expected rejection untested. Lifecycle views retained; no unsupported destructive attempt.

MODEL001 partial from this batch's create-only probe is superseded by separate actual ownership full exact PASS on the same candidate (identity-default-master008.md). No prior candidate inherited.