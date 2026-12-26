# Release5 administrative independent black-box QA
Candidate e2a9f57625d0dd3e3de080b2c1dfab11b8b5e057. Synthetic isolated owner-provided running instance; Chromium desktop 1440x1000 and mobile 390x844. Only original specs, rendered browser, and observed HTTP contracts. No repository implementation, developer tests, PG/Redis or private runtime files read. This is scoped regression evidence, not 100% coverage.

| Prior release4 finding | Release5 result | Evidence |
|---|---|---|
| BR-012 §19 readiness absent / frames 744:1504, 790:93 | FIX VERIFIED | list 5/8 / 3 blockers; desktop and mobile detail includes MISSING_PRIMARY_MEDIA, NO_SALE_READY_VARIANT, DEFAULT_VARIANT_REQUIRED with repair navigation. |
| §19 generic 500 on incomplete publication | FIX VERIFIED | UI disables publish; actual normal admin save HTTP contract with current revision and requested published state returns 422 PRODUCT_NOT_PUBLISHABLE, structured issues (code/field/message/scope/section/target_id), remains private draft. |
| ACC-ADM-002 incorrect common header identity | FIX VERIFIED | anonymous displays no person's name; actual separate QA admin and QA support identity labels present only after successful session loads; support permissions accounts 200, admin products/promotion/content 403. |
| BR-017 gallery mutation made own open SKU editor stale | FIX VERIFIED | gallery image made primary, same tab saved SKU 200 (without reload), observed persisted price 125000 VND, stock4, explicit default. Genuine competing tab stale write still receives STALE_PRODUCT_MODEL; first writer preserved. |
| AFS-ADM-001 human order ref search | in progress, independent operator suite | returns.py |

Additional actual pass: enum and option creation, pack master creation, dimension and combination preview, selected generation (created SKU), promo creation/activation, CMS draft privacy and subsequent publication. The combined test's immediate typed publication after *another* tab actually saved a new revision correctly returns a stale 409; this is not the old same-tab defect. Final positive publication requires refreshing the original tab after actual external update; not yet independently confirmed in this run. The evidence includes this negative response rather than suppressing it.

No matching original admin Figma target screenshots in the supplied set (only desktop/mobile header and mobile public catalog): all admin pixel-parity acceptance remains OPEN. No complete suite across all SRS, positions, permissions, bulk combinations, CMS schedules, payments, returns or review moderation. Do not claim full acceptance.
