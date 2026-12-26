# Independent QA round 1 — reconstructed defect and repair register

This is a reconstruction from the coordinator's original independent QA summaries following a cloud VM reset. **It is not the original QA report, a claim that all visual states matched, or QA round 2 sign-off.** The original ephemeral local screenshots/logs were lost when the computer was reprovisioned. Retain the exact pre-repair Git checkpoint as the audit base.

- Frozen QA round 1 source: `c3d3d72f91c6868156bc2efc4e3566dd7f2c54dd` (Git tree `c07ee6d5c9d074ad6ad57d49c93767435a16883a`).
- Coordinator-reported round 1 counts: storefront **78/81**; commerce **22/26**; account/business **51/53**; admin **five defects**; visual/a11y **three defects**; API **64 pass, 0 fail, 3 blocked**. These counts are not a requirement coverage denominator.
- Source recovery: all 358 tracked checkpoint files were restored from the authorized private repository; blob hash, mode, and recomputed Git root tree matched exactly. No local secrets, build caches or real records were restored. Rust 1.101, PostgreSQL 17.12, Redis 8.0.2 and Chromium were provisioned anew for synthetic development tests.
- Visual block: 516 full Figma reference exports remain unavailable. They are unverified, not adjudicated product bugs and not automatic passes.

| # | Area / defect | Severity (QA summary) | Observed issue in round 1 | Repair scope / owner |
|---|---|---|---|---|
| 1 | SF-01 | Minor | Catalog category H1 changed but supporting copy remained generic, both widths; catalog/02 §14 | Category-specific supporting copy — Storefront |
| 2 | SF-02 | Medium | Zero-stock PDP still exposed interactive quantity/stepper; PDP §38 | Disable unavailable quantity controls — Storefront |
| 3 | SF-03 | Medium | A stale in-stock tab remained optimistic/CTA enabled after authoritative out-of-stock add denial; catalog/04 §39.3, frames 954:3168/3311 | Reconcile server denial and unavailable UI state — Storefront |
| 4 | VIS-01 | P2 | 390px recommendation rows y1929/2057 vs reference y1908/2036; reason 24px vs 16px | Measured row spacing and reason typography — Storefront |
| 5 | A11Y-01 | P2 | Main landmark absent in 30/61 sampled routes | Single shell main, remove duplicate child mains, functional skip target — Foundation + child owners |
| 6 | A11Y-02 | P3 | Generic unchanged document title/body focus after PDP navigation | Route-aware titles and main focus — Foundation |
| 7 | QA-MEM-01 | P3 | Duplicate normalized invitation (uppercase retry) produced stale success plus 409 error | Clear contradictory feedback, retain exact API rejection — Account/business |
| 8 | B2B labels | P3 | Raw async/consulting codes shown instead of Vietnamese labels | Central presentation map, customer/staff display — Account/business |
| 9 | Admin readiness projection | P2 | No draft publish readiness projection | Authoritative server readiness with structured reasons and UI — Admin |
| 10 | Admin incomplete draft publish | P2 | Incomplete draft Publish gave generic 500 instead of 422 PRODUCT_NOT_PUBLISHABLE (BR-012, 744:1504/790:93) | Structured rejection without silent mutation — Admin |
| 11 | ACC-ADM-002 | P2 | Wrong hardcoded staff identity even anonymous | Actual safe staff session identity, anonymous state — Admin |
| 12 | Admin stale self-edit | P2 | Gallery save then SKU save produced stale 409 | Advance revision only for own known consecutive gallery mutation — Admin |
| 13 | AFS-ADM-001 | P2 | Human receipt code search failed, internal UUID shown (978:7879/7880) | Search/display authoritative receipt code, UUID only internal — Admin |
| 14 | C-I10 | High | Assembly not associated with each eligible line SKU | Exact variant-line quantity selection, per-unit fee, immutable commitment and eligibility — Commerce |
| 15 | Payment cost display | Medium | Payment step hid selected delivery and assembly charges | Authoritative quote cost breakdown through payment step — Commerce |
| 16 | Pickup recipient context | Medium | Pickup required irrelevant home address, showed fabricated address and hid alternate collector (Checkout §§17,19,22–23) | Method-owned validation, actual configured venue and alternate collector, delivery-only address — Commerce + Backend |
| 17 | Checkout stale quote | High | Cart changed from 6.38M to 9.57M VND on direct checkout; stale subtotal/coupon remained (actual mischarge not observed) | Invalidate quote across cart, coupon, service and fulfillment context changes before placement — Commerce |

## Checkpoint protocol and evidence

Each finished small task is committed and pushed immediately to its own private repair branch after the scoped check passes. All branches derive from the verified QA1 parent; each update uses an expected-head non-force update. Main remains the last verified integrated snapshot until integration checks pass. A scoped developer check is not independent QA. A shared integration failure requires fixing the causal branch and rerunning, not marking untested work as passed.

Initial verified task checkpoint examples (additional commits may follow):

- Backend `394e8fd78ae0910a21d034e5f8dad3414ac0f4b1`: actual Rust validation module 3/3 scoped tests; added isolated HTTP regression for pickup omission, delivery rollback and idempotency. Full live HTTP verification tracked in integrated candidate.
- Account/business `add78662f198a260f1d17a4d84cedbe35f56dcc0`: label-map Node tests 2/2; final branch head `ea093e658a22a6a8035a5db44ffba12ddc3a0ab5` after actual browser/API QA-MEM-01 and B2B labels checks at 390/1440px (4/4).
- Foundation `3ef34bf34735b34feb1a05e9ae1574bc0be126a2` and `eaf8ecb74c47f2382f4246c4ad9738d11b6351d2`: router and Content tests; 36 Chromium sampled mock route/viewport A11Y checks.
- Storefront `81b63152d8bff9d3af4ce98893f65b5a72bacf90`: scoped mock-browser category and measured 390px recommendation geometry checks; final head `464cb073475bcb7222652d4540ef90cd602c8e17` after actual Chromium with synthetic PG/Redis/API validated SF-01/02/03 at both widths and VIS-01 measured row positions y1908/2036.
- Commerce `3027e2d8e8ed9b594bf43347ed386747ebd6f62f` and `536570b6894d827d1ee2d3b5d556cfcbce120447`: 6 Node tests, mock Chromium both widths and 22 commerce route/viewport A11Y checks. Real HTTP/browser regression tracked separately.

Independent QA round 2 must use only actual running candidate UI and HTTP, authorized original SRS/Figma inputs, and synthetic credentials. Record pass/fail per defect, remaining reference blocks, and regression results; do not read implementation or developer tests.


## Final integrated development evidence before independent QA round 2

Final worker branch heads frozen for integration:

- Storefront: `464cb073475bcb7222652d4540ef90cd602c8e17` — SF-01/02/03 actual API+browser at 390 and 1440; measured available catalog VIS-01 row geometry.
- Foundation: `eaf8ecb74c47f2382f4246c4ad9738d11b6351d2` — 36 sampled mock-browser route/viewport accessibility checks; final live production bundle self-check at 390/1440 has one main landmark and real API responses.
- Account/business: `ea093e658a22a6a8035a5db44ffba12ddc3a0ab5` — four real Chromium invitation and labels regressions across both widths, one pending invitation after normalized duplicate.
- Admin: `961e4c0e75b6629291650e318c08174af721f7d5` — real readiness 422/rollback, private draft, valid publish, gallery own revision and external stale refusal, named staff session identity, receipt-code support search and browser regressions.
- Commerce: `051ef4202b1dc7cfe25bb25918fa0e62723a5a3d` — real API plus actual Chromium at both widths; line-specific assembly, coupon reprice 638k→957k, fee-inclusive total 8.843M, pickup blank address/venue/collector. An additional hidden mobile payment cost-summary defect was found during developer regression, corrected and rerun successfully.

Integrated developer checks: Rust **21/21 unit tests**; Svelte **0 errors/0 warnings**, frontend **26/26 unit tests**, live-mode production build successful. **15/15 fresh PG/Redis HTTP fixture runs** passed (14 suites plus sandbox-disabled run). This includes new pickup/address rollback, assembly quantities/fees/venue, derived readiness/media CAS; existing cross-domain acceptance suites. A stale cached baseline binary was detected by HTTP probes; a forced package-only rebuild produced the verified v2 executable. New API routes were then probed via actual HTTP before all regression runs. The portable runtime launcher was self-tested with production live static assets, named synthetic staff, 390/1440 Chromium, new real routes and no database/cache/bootstrap credentials in the QA child environment.

These are developer verification results, not independent QA round 2 outcomes or 100% SRS/Figma acceptance. Independent QA must use the frozen runtime, spec-only bundle, independently authored scripts and report its exact pass/fail/blocked outcomes.
