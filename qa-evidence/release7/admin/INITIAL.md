# Release7 admin QA initial regression + aftersales
Candidate 9cefccb1eaa3251e68354bf8a61ac97c62e0c1fd, tree b594589b8fcf5cdf963da4f96fe6073fd6e233f4. Independent actual Chromium/UI and supported admin HTTP; synthetic disposable runtime. Only canonical original SRS/BDD and prior independent QA artifacts, never implementation, DB/cache, or developer tests. No real payment, message or fulfillment.

All six release6 admin defects verified fixed:
- MODEL-002: explicit draft slug edit and rename preserves slug; duplicate refused exact PRODUCT_SLUG_ALREADY_EXISTS.
- MODEL-005: ordered gallery and primary replacement; duplicate *ProductImage entity UUID* across two model galleries denied, independent readback both galleries proves only one owner; distinct UUID reusing underlying asset path allowed.
- MODEL-009: normal active UI Ngừng kinh doanh → archive. Public list and detail absent; republish INVALID_PRODUCT_LIFECYCLE_TRANSITION and slug reservation PRODUCT_SLUG_ALREADY_EXISTS exact.
- MODEL-010: last sale-ready variant inactivation refused exact VARIANT_NOT_SALE_READY, active remains public.
- MODEL-014: published slug immutable exact PRODUCT_MODEL_NOT_DRAFT.
- MODEL-015: draft archive transition denied exact PRODUCT_MODEL_NOT_ACTIVE; draft remains.
Additional: MODEL-001 API create with omitted slug and explicit distinct id now generates grip-handle-a from name; complete aggregate ownership not separately graded. MODEL-013 draft/archived delete denied INVALID_PRODUCT_LIFECYCLE_TRANSITION and absent PRODUCT_MODEL_NOT_FOUND; Active subcase pending supplemental. MODEL-008 actual fixed typed value + dimensions/gallery/explicit default publication succeeds and public listing; MODEL-012 stale publish rejects, keeps winning revision. Prior signed-in staff/support identity, unnamed guest, support denial, readiness structured 422 and mobile blocker display, same-tab gallery→SKU persistence all pass.

G12 AFS-ADM-002/PART-001/QLT-001 targeted regression PASS: actual synthetic guest COD order GR-089D0D357513 delivered through staff controls. Submitted two distinct cases (part and quality) for same purchased Mộc SKU, identical quantity1 and neutral description. Both shown under real staff directory/detail with separate meaningful canonical labels, same human order code and source purchased item. Actual GET /admin/support-cases returns separate IDs and distinct intent values, identical line_id, quantity and description. Original scope broader G12 not all clauses certified.

Evidence retest.py/json and aftersales.py/json, each actual run; supplementary exact scenario runner follows. No 100% SRS/visual claim. Admin Figma source raster missing; visual parity unverified.