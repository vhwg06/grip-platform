# Independent black-box R11 storefront
Candidate: a26d27a558f338d0ff183c30c9e1de257328d463. Actual isolated local product only; staff/customer normal UI and real HTTP projections; no implementation source, developer tests, DB, cache, runtime internals, external payment or order placement. Canonical BDD public-query and product-preview original SRS pinned bundle.

## Current exact case dispositions
- PREVIEW-001 PASS (private Draft actual GET projection and public 404/list exclusion).
- PREVIEW-002 PASS (ordered model/gallery, fixed value, color/length dims and options; no forbidden operational state).
- PREVIEW-003 PASS (explicit Red 200mm default at 180k and own image; cheaper Blue 300mm 100k not selected).
- PREVIEW-004 PASS (technical only 25cm→26cm canonical scaled 260000000, identity and selection unchanged).
- PUBLIC-001 PASS (ordinary active, draft, discontinued fixture; only eligible Model IDs list, sale-ready variants, no standalone Variant).
- PUBLIC-002 PASS (stable slug, name/content/category, ordered gallery/dimensions/options, current prices, typed canonical technical, private non-active 404, no inventory/warehouse/order/claim state).
- PUBLIC-003 PASS (actual browser initial SKU qa-red200 and price/media/checked options default rather than cheaper alternative).
- PUBLIC-004 PASS (exact Red/M resolved; empty, partial, unexpected, inactive Green/M, zero-price Red/L all return null).
- PUBLIC-005 PASS (equivalent 20 cm resolves same 200mm Variant).
- PUBLIC-006 PASS (ordered compatible options, inactive Green omitted, incompatible options excluded).
- PUBLIC-007 PASS (own Red media priority, Blue model fallback, both gallery records).
- PUBLIC-008 PASS (two active categories, requested QA Handles page1 limit1 only its model).
All 12 exact current pass, no inherited outcomes.

## Additional UI
SF02/SF03: 4/4 current pass across 390/1440, stock 8→0 via ordinary local staff edit, stale Add rejects with explicit out of stock and qty2 retained, fresh disabled quantity/tambah; restock fixture via normal operator.
SF04 detached pending Add: 18/18 current pass across both widths × logo/content/account, actual 650ms client transport latency, 96–199ms detach before response, one visible live status confirming Mộc dark qty2; exact cart line dark qty2 6.38m, no duplicate notice at checkout entry. No order placed.

Artifacts: bdd-cases.json, public-detail.json, draft-preview.json, red-m-public.json, pending-latency-settled-cases.json; independent harness scripts archived. Local screenshots in QA results directory; binary images not archived here. No fresh confirmed defect in tested scope. No broader 100% SRS/Figma claim. Earlier Guardian-denied checkout G38 and CMS publication G46 were not retried or delegated.
