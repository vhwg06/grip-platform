# R20 lifecycle regression checkpoint

Exact frozen `948a06fa166f6db0cec0db598e9e847802c20572`. Actual R20 independent staff/guest UI+normal API on disposable synthetic records only. Current retest results:
- MODEL002 PASS, explicit Draft slug edit and rename stable, duplicate PRODUCT_SLUG_ALREADY_EXISTS.
- MODEL005 PASS, gallery order/primary preserves unique ProductImage ownership, same asset reused as distinct image entity.
- MODEL008 PASS, typed ready/primary/default + real fixed value, actual published public.
- MODEL009 PASS, ordinary actual UI discontinued, guest list/detail absent, republish INVALID_PRODUCT_LIFECYCLE_TRANSITION and archived slug cannot be reused.
- MODEL010 PASS, last sale-ready deactivation VARIANT_NOT_SALE_READY.
- MODEL012 PASS, stale publication STALE_PRODUCT_MODEL; prior edit and Draft unchanged.
- MODEL014 PASS, published slug PRODUCT_MODEL_NOT_DRAFT.
- MODEL015 PASS, direct Draft archive PRODUCT_MODEL_NOT_ACTIVE.
- MODEL013 partial subchecks current Draft and Archived delete INVALID_PRODUCT_LIFECYCLE_TRANSITION; absent PRODUCT_MODEL_NOT_FOUND; active subcase pending next independent batch. MODEL001 normalized new Draft slug initial subcheck PASS; aggregate complete in next batch.
- Current identity: anonymous no synthetic staff name, actual staff name, support role and Catalog API403 PASS. Same-tab actual gallery save→SKU save no stale regression, readiness 422 three blockers and mobile display PASS. No confirmed defect in scope. No raw payload/private record IDs committed.