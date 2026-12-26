# Release5 independent black-box QA round 2 — consolidated handoff

**NOT ACCEPTED.** Candidate `e2a9f57625d0dd3e3de080b2c1dfab11b8b5e057`, exact tree `c1dfa465c30a14fbc4c90c9f639ea75226d274f8`. The six independent workstreams evaluated a frozen, isolated running UI and real HTTP interfaces with synthetic accounts and canonical SRS/Figma inputs only. QA authored its own test scripts. No direct database/cache access, production orders, real tender, or inspection of the implementation was used by QA. This is an archival coordinator summary, not a new independent assertion or 100% certification.

## Independently observed results

| Workstream | Result and limits |
|---|---|
| Storefront | 68 PASS, 10 FAIL records (two initial records and eight repeated actual UI failures of the **same new SF-04** defect), one harness block resolved later. All three previous storefront regressions independently pass both widths. |
| Commerce | 19 bounded checks pass, 0 failed; 241 browser-associated HTTP responses. All four prior commerce defects verified across desktop/mobile. |
| Account/business | 51/51 sampled checks pass, 31 distinct criteria; both prior P3 defects repaired. No new defect in tested scope. |
| Admin | All five prior defects independently pass; final positive publication 16/16 and returns 4/4. Intermediate expected 409 preserved as genuine concurrent edit. No new defect in tested scope. |
| Visual/a11y | VIS-01, A11Y-01, A11Y-02 targeted retest pass. 80/80 sampled main landmarks, title/focus navigation and geometry. Whole-screen raster gate **not accepted**. |
| Functional API | 60 pass, 0 fail, 3 blocked, 113 recorded calls. Concurrent last unit/coupon and idempotent placement covered. |

These are overlapping sample/assertion counts, not unique product requirements, not a denominator for percentage SRS coverage. All 17 adjudicated round-one defects were retested successfully in their assigned lanes; one new repeatable medium SF-04 was identified.

## New material defect SF-04

Catalog/PDP add remains visibly pending while the header Cart link is enabled. In 8/8 repeated actual UI attempts (4 per viewport), clicking Cart immediately after Add loses the intended variant/quantity and the cart stays empty without error or recovery. Wait-for-confirmed-success control 6/6 preserves exact variant/quantity through refresh. No duplicate order or oversell observed. SRS catalog/04 §39.3 pending/success/error and catalog/06 §57. Repair must finish or explicitly defer/cancel with recoverable feedback across navigation, avoid duplication, and receive independent retest with actual rapid navigation, success, rejection/retry, and ordinary cart/checkout controls. Commissioned release6 development is separate from this immutable release5 evidence.

## Visual acceptance and SRS limits

One full-screen reference actually compared (mobile catalog 864:4562): 54.295% exact pixels, 9.280% pixels >10/255 RGB-channel difference, MAE 3.988/255. Recommendation row geometry repaired (y1908/2036, 342×112; reason 16px), but full raster remains unmatched. Two component references: mobile header 98.922% exact, desktop header 82.039% exact; these are component comparisons, not two full-screen passes. **516 of 517 full-screen reference exports unavailable**, blocked rather than passed or adjudicated product failures. Fixture differences (reference 42 products vs seed 3), asset/typography provenance and reference export size are material. Missing full references cannot be certified by mock or inferred geometry.

Independent API blocked last collection slot capacity known fixture, outage/fault fixture, and real external tender/invoice provider outcomes. Other unexhausted areas include independent additional assembly scheduling/alternative slot capacity, quote TTL boundaries, all specialized support and aftersales outcomes, complete business/member permutations, review and saved-list edge cases, master/bulk/reference/permission permutations, CMS schedule/media cases, fault/concurrency/load, WCAG completeness and all canonical lifecycle requirements. The original seven canonical Gherkin files (62 named scenarios) are recovered separately for future coverage mapping; a separate gap inventory is maintained by the QA API owner. No 100% SRS or Figma claim.

## Durable evidence archive

All branch heads below were checked by the coordinator before preparing this summary. Branches contain independent case reports/scripts, sanitized synthetic traces and approved screenshots/diffs only. Branches are separate from product candidate and all developer-source repairs; runtime temp files, real PII and credentials excluded. Screenshot bytes were verified against their Git blob SHA without resizing. Review reports and source references in the evidence trees, not implementation files. Original Figma reference inputs remain in the separate authorized spec-only package.

- [qa/release5-api](https://github.com/vhwg06/grip-platform/commit/84a95b4c88fe605b01ded9c3f972af3d73be0c03) — `84a95b4c88fe605b01ded9c3f972af3d73be0c03`, `qa-evidence/release5/api/`.
- [qa/release5-account](https://github.com/vhwg06/grip-platform/commit/31870f7a6f9d0c12ea0d8b0f42758082dc161daa) — `31870f7a6f9d0c12ea0d8b0f42758082dc161daa`, `qa-evidence/release5/account/`.
- [qa/release5-admin](https://github.com/vhwg06/grip-platform/commit/38c95fd4b182d8b718d2e823dcd1eee591f46e61) — `38c95fd4b182d8b718d2e823dcd1eee591f46e61`, `qa-evidence/release5/admin/`.
- [qa/release5-commerce](https://github.com/vhwg06/grip-platform/commit/db3c845b0b85d54fe4d7526a49b3c824d0ce0616) — `db3c845b0b85d54fe4d7526a49b3c824d0ce0616`, `qa-evidence/release5/commerce/`.
- [qa/release5-storefront](https://github.com/vhwg06/grip-platform/commit/8ad83bf68d0f454379cc01baf56c8504cc001094) — `8ad83bf68d0f454379cc01baf56c8504cc001094`, `qa-evidence/release5/storefront/`.
- [qa/release5-visual](https://github.com/vhwg06/grip-platform/commit/3b2c7cf778b4cd1037763a695887984887a686c2) — `3b2c7cf778b4cd1037763a695887984887a686c2`, `qa-evidence/release5/visual/`.

Release5 hosted product CI run 51937935370 completed successfully. Developer verification (21 Rust unit tests, 26 FE unit tests, 15/15 local HTTP suites) is separate from independent QA and does not close SF-04 or visual/SRS gates.

Next action: freeze and publish a private release6 integration candidate after targeted developer fixes; run independent actual UI/HTTP regressions against that exact SHA; preserve evidence on new QA branches. Main stays last verified checkpoint until authorized acceptance criteria are met. No visual exact-match certification without complete canonical references.
