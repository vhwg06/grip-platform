# GRIP release5 independent visual/accessibility QA
**Candidate:** e2a9f57625d0dd3e3de080b2c1dfab11b8b5e057; base tree c1dfa465c30a14fbc4c90c9f639ea75226d274f8. **Visual gate still NOT ACCEPTED.** Prior measurable issues VIS-01, A11Y-01 and A11Y-02 pass targeted regression. Exact full-screen design match remains unmet.

**Provenance and boundaries.** Actual isolated candidate web UI; Chromium 158.0.8127.0 on Linux, Vietnamese locale, device scale 1. Synthetic test users and fixtures only. QA-created scripts interact with browser/UI and inspect browser accessibility tree, computed colors/geometry; no application code, developer tests, DB/cache access or runtime internals. Canonical SRS origin 924e743193d7d2b0eb4e9253d05fc4c4542243db, GRIP Figma page 514:557, spec-only package grip-qa-spec-r2.

## Round1 regression
- **VIS-01 PASS**: at 390 width, section y1808 matches target; reason height16; recommendations y1908 and y2036, each 342×112 exactly. No remaining +21px row displacement. Supporting reason line y1861 vs expected y1860, heading y1829 vs 1828; not exact raster parity. Catalog overall >10 RGB-channel diff decreases 11.359% → 9.280%, MAE 5.814 → 3.988.
- **A11Y-01 PASS**: all 80/80 sampled route × widths expose exactly one main landmark, including prior failing public account/business, anonymous admin and five authenticated staff modules. 55 anonymous + 25 authenticated. No duplicate main.
- **A11Y-02 PASS**: keyboard navigation from Ghế băng to Ghế băng Mộc moves focus to MAIN and document title changes accordingly. Next Tab reaches breadcrumb. Category selection updates title Ghế sofa, preserves active category control and updates polite result count 3 → 0. Five distinct staff pages have specific titles. Duplicate title of shared account/business sign-in page not a distinct-view regression.
- Menu opens by Enter; first Tab reaches nav; Escape restores trigger. Filter dialog exposes role and focus on close, Tab traversal and Escape returns focus to filter trigger; brief BODY focus between dialog cycle is browser chrome, not exposure of a background page control. Skip link has dedicated fresh test: initiating link "Đến nội dung chính" via Enter moves to MAIN and preserves /products/moc. Admin invalid synthetic credentials settle with visible role=alert "Vui lòng đăng nhập." (generic message).
- All 80/80 route × viewport samples: document scrollWidth equals viewport; one visible H1; lang vi; no sampled unnamed links/buttons/textboxes/comboboxes/checkboxes/radios; no detected broken visible images or missing alt attributes. Does not validate alternative-text quality or every component clipping issue. 13 mobile catalog solid-background text sample contrast min 4.694:1. Not a comprehensive WCAG or actual screen-reader test.

## Pixel comparisons (not 100% accepted)
| Canonical reference | Exact pixels | >10/255 diff any channel | MAE /255 |
|---|---:|---:|---:|
| 864:4562 catalog 390×2220 source, native export 180×1024 | 54.295% | 9.280% | 3.988 |
| Mobile header 637:104, 390×64 | 98.922% | 0.657% | 0.233 |
| Desktop header 637:103 1408×72 source, export 1024×53 | 82.039% | 7.158% | 3.000 |

Actual captured at source design dimensions, resized with Lanczos to original export pixel dimensions; no masks/retuning alignment. Reference product count 42 vs seed 3, differing CTA/data and image sourcing, font/raster differences limit pixel-match interpretation. Utility icons in live header differing from nearly blank exported slots remain a reference/SRS ambiguity; don't hide required functional controls. Header component comparisons are separate from full-screen counts.

**517 full-screen frames: 1 compared, not exact; 516 BLOCKED by absence of original full-screen reference PNG.** These 516 are not confirmed defects. All available images compared; no further exact screenshot parity assertion possible until matching fixtures, original asset provenance and original references are available. No new independently verified material layout or accessibility defect beyond remaining visual discrepancies. No 100% release signoff.

## Evidence
qa.py, supplement.py, results.json, supplement.json, frame-verdicts.csv. Actual and amplified-diff PNG screenshots. Frame-verdicts CSV independently compiled from canonical spec inventory. Manifest hashes refer to files included in the private evidence branch; original source reference rasters excluded from re-upload. Complete per-route browser evidence is in results.json. Viewport sampling widths 320,390,768,1024,1440 across public catalog/collections/search/product Mộc/cart/checkout/account/business/content/orders/admin login and actual authenticated admin products/orders/aftersales/business/promotions. Fresh separate runtime for supplemental skip/contrast/sign-in validation. No browser zoom modes, other browser engines or missing original Figma states verified.
