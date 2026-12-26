# Catalog Public traceability

**Scope:** Shopper-facing read model, Browse, PDP and handoff. Catalog Admin, order writes, stock ledgers, promotion authoring, reviews moderation and B2B intake belong to their modules. Do not infer full SRS coverage from a passing smoke test. Full source diagrams and audited requirements are in [srs/catalog](srs/catalog/).

## Evidence key

- **R**: four Rust unit tests in `backend/src/catalog_public.rs` (canonical lengths/labels, completeness, compatibility, ambiguity).
- **H**: `backend/tests/catalog_public_acceptance.py`, HTTP against Axum with fresh real PostgreSQL 17 and Redis; nonpublic lifecycle/stock and commerce advisory exercised separately. Database mutations are guarded to a disposable local `grip_test` only.
- **M**: `frontend/tests/storefront-browser.cjs`, Playwright actual Chromium at 390px and 1440px in fixture mode. Eight y-anchors matched 390px source to within 2px. Tests check responsive overflow, filters, a 4-piece SKU × quantity two, search, missing slug and console. `frontend/tests/storefront-domain.test.mjs` adds two fixture logic tests.
- **L**: `frontend/tests/storefront-live.cjs`, real seeded PG/Axum + same-origin Vite + Chromium; see execution instructions below. `backend/tests/catalog_browser_seed.py` guards against non-test DBs.
- “Verified” below is limited to the particular claimed behavior. “Partial” includes a missing check, data contract, broader acceptance path, or exact visual reference. A frame's functioning state is not a pixel-certification.
- Only Figma frame 864:4562 provided its rich context and screenshot before read quota exhausted. Source metadata covered all 42 frames. [QA images](evidence/storefront/) include the limited-resolution original for mobile Browse and actual desktop/mobile renders. To certify parity we need reference exports and original assets for the remaining frames, a full design catalog for representative two-row/42-product states, and screenshot comparison at each frame size.

## Catalog domain/SRS IDs

| SRS ID | Implemented surface and authority | Test/evidence and status |
|---|---|---|
| BR-003 / PUBLIC-001 | Browse → `GET /catalog/products`. Published product models only; same-model SKUs not listed separately. | **Verified read behavior**, H: 3 models, two pages, excluded draft/non-sale-ready. Admin writes tracked separately. |
| BR-004 / PUBLIC-002 | PDP → `GET /catalog/products/:slug`; unique `products.slug`, explicit default price/SKU. | **Verified read behavior**, H: lookup follows unique slug, opaque ID not a fallback. Administrative immutability not certified here. |
| BR-006 | PDP → complete finish/size/pack; compatible set computed by read service. | **Partial** R/H exact keys, missing/empty/extra return no variant. Current persisted dimensions are 3 named columns, not arbitrary Catalog vocabulary. |
| BR-007 / PUBLIC-004 / PUBLIC-005 | Resolver → exact identity, normalized physical lengths, case/space trimming; reject ambiguous identities. | **Partial** R/H. Canonical typed attributes/option IDs beyond three seeded dimensions are not implemented here. |
| BR-009 / PUBLIC-003 | Active eligible SKU with positive VND price and exact semantic key shape. Active alone is insufficient. | **Verified fixed-schema read behavior**, H: active/discontinued and zero-price exclusions; stock is not a filter. General admin vocab remains separate. |
| BR-010 / PUBLIC-002 / PUBLIC-003 | Explicit `products.default_variant_id` FK drives displayed SKU and amount. | **Verified public behavior**, H/M. No implicit cheapest/first fallback. |
| BR-011 / PUBLIC-007 | Ordered media and variant assignments use composite FKs; primary variant photo overrides product photo. | **Verified projection**, H: distinct photo and product fallback, one product's media only. Only one genuine media seed per model is supplied. |
| BR-016 / PUBLIC-001–008 | Catalog public DTOs exclude stock/warehouse/order/purchase-limit/warranty state. Advisory deliberately lives in a separate Cart route. | **Verified tested H read predicates**, not all upstream acceptance features. See independently enumerated scenarios below. |
| PUBLIC-006 | Compatible option enumeration derives from visible sale-ready variants with ordered dimensions (finish/size/pack). | **Partial**, R/H. Arbitrary configured option sort ordering beyond the 3 named dimensions not represented; confirm against original binding. |
| PUBLIC-008 | Exclusion of private operational fields, exact public resolution and ready data. | **Partial**, H safe-DTO assertions; original `behavior.feature` bindings are not bundled in the supplied SRS snapshot. Do not misreport as upstream feature execution. |
| P001 (Promotions) | List + PDP → independent per-SKU automatic quote. Regular/offer separate; strict no coupon/Flash Sale inference. | **Verified listing integration** L. Quoting/checking out uses Commerce's authoritative endpoint; no flash campaign type in P001. |
| P003 (Business Solutions) | PDP links to `#/business/new?type=order&source=product` with actual product/variant/qty only for bulk context. | **Verified link activation** L; full intake/proposal/order ownership remains Business Solutions. |
| Catalog §22, PUBLIC-001 | Deterministic paged models and honest subset/total. | H: sorted reliable tie-breakers + has_more; **verified**. |
| Catalog §22, PUBLIC-002 | Detail for stable slug; no public Draft detail. | H: approved visibility and explicit slug path; **verified**. |
| Catalog §22, PUBLIC-003 | Eligible public SKU+default, invalid default not public. | H: zero price/inactive branches; **verified**. |
| Catalog §22, PUBLIC-004 | Exact selected dimensions only. | R/H complete/extra/missing/human labels; **verified on implemented vocabulary**. |
| Catalog §22, PUBLIC-005 | Canonical numeric representation. | R/H: 1000 mm, 100 cm and 1 m resolve identically; arbitrary typed scopes remain **partial**. |
| Catalog §22, PUBLIC-007 | Scoped media projection. | H assignment, ordered primary/fallback, **verified**. |
| §§53–55 Browse/PDP/Configuration walks | Mobile/desktop browse, real cart add, full exact SKU state, live availability, delivery/pickup, qty separate from pack. | M/L/H exercised; **partial** due visual differences, original dataset unavailable. |
| §§56–59 Visual evidence and final gate | Header (foundation), category/bridge, controls, results, continuation, recommendations, PDP and cart. | **Partial/open**: M checks 8 anchors; several source-specific states await original frames, photographs/curated information/complete design content. No invented 42-result inventory, dimensions or reviews. |

## Figma frame ledger

All rows except 864:4562 have metadata only. “Partial” refers to implementation + tests, not a verified visual match.

| Figma node | Frame/state | App route/component | API/storage | Evidence / status |
|---|---|---|---|---|
| 864:4561 | Browse / Loaded / Desktop 1440 | `#/catalog` · Browse.svelte | GET /catalog/products; catalog_product_media | **partial** · M · filters/read images and eight 390px source y-anchors; desktop reflow. |
| 864:4562 | Browse / Loaded / Mobile 390 | `#/catalog` · Browse.svelte | GET /catalog/products; catalog_product_media | **partial** · M · eight source anchors match (0px delta in current render); actual content differs, no full-image pixel equality. |
| 864:4563 | Product detail / Default Variant / Desktop 1440 | `#/products/:slug` · Detail.svelte | GET /catalog/products/:slug; products.default_variant_id | **partial** · H · explicit default; M · selected finish,size,pack; L · default SKU in live. |
| 864:4564 | Product detail / Default Variant / Mobile 390 | `#/products/:slug` · Detail.svelte | GET /catalog/products/:slug; products.default_variant_id | **partial** · H · explicit default; M · selected finish,size,pack; L · default SKU in live. |
| 864:4565 | Product detail / Selection resolved / Automatic discount / Mobile 390 | `#/products/:slug` · Detail.svelte | POST /catalog/products/:slug/resolve + /promotions/catalog-prices | **partial** · H · exact resolver; L · automatic pricing on tile. PDP effective-price capture pending. |
| 864:4566 | Product detail / Selection resolved / Automatic discount / Desktop 1440 | `#/products/:slug` · Detail.svelte | POST /catalog/products/:slug/resolve + /promotions/catalog-prices | **partial** · H · exact resolver; L · automatic pricing on tile. PDP effective-price capture pending. |
| 867:7203 | Product detail / Selection unavailable / Desktop 1440 | `#/products/:slug` · Detail.svelte | POST /catalog/products/:slug/resolve | **partial** · R/H · invalid combinations and excluded inactive SKU; no canonical screenshot. |
| 867:7284 | Product detail / Selection unavailable / Mobile 390 | `#/products/:slug` · Detail.svelte | POST /catalog/products/:slug/resolve | **partial** · R/H · invalid combinations and excluded inactive SKU; no canonical screenshot. |
| 924:112 | Browse / Filter applied / Group expanded / Desktop 1440 | `#/catalog` · Browse.svelte + Filters.svelte | GET /catalog/products?max_price= | **partial** · M/H · filter/price; desktop expanded reference missing. |
| 924:243 | Browse / Filter open / Mobile 390 | `#/catalog` · Browse.svelte + Filters.svelte | GET /catalog/products | **partial** · M · open mobile filter and apply. |
| 952:1600 | Browse / Product tile / Direct add / Success / Desktop 1440 | `#/catalog` · ProductCard.svelte | POST /cart/eligibility + /catalog/products/:slug/resolve | **partial** · L · single sellable SKU adds to cart; no reference. |
| 952:1733 | Browse / Product tile / Direct add / Success / Mobile 390 | `#/catalog` · ProductCard.svelte | POST /cart/eligibility + /catalog/products/:slug/resolve | **partial** · L · single sellable SKU adds to cart; no reference. |
| 952:1803 | Browse / Product tile / Requires options / Desktop 1440 | `#/catalog` · ProductCard.svelte | GET /catalog/products (variant_count) | **partial** · M/L · multi-SKU model navigates to PDP; no arbitrary selection. |
| 952:1936 | Browse / Product tile / Requires options / Mobile 390 | `#/catalog` · ProductCard.svelte | GET /catalog/products (variant_count) | **partial** · M/L · multi-SKU model navigates to PDP; no arbitrary selection. |
| 952:2006 | Browse / Product tile / Pending / Desktop 1440 | `#/catalog` · ProductCard.svelte | resolver + advisory | **partial** · Disables submit in-flight. No frame-specific comparison or injected-delay capture. |
| 952:2139 | Browse / Product tile / Pending / Mobile 390 | `#/catalog` · ProductCard.svelte | resolver + advisory | **partial** · Disables submit in-flight. No frame-specific comparison or injected-delay capture. |
| 952:2209 | Browse / Product tile / Error / Desktop 1440 | `#/catalog` · ProductCard.svelte | resolver + advisory | **partial** · Retry available after error. No frame-specific comparison or injected-failure capture. |
| 952:2342 | Browse / Product tile / Error / Mobile 390 | `#/catalog` · ProductCard.svelte | resolver + advisory | **partial** · Retry available after error. No frame-specific comparison or injected-failure capture. |
| 954:2902 | Product detail / Missing Selection / Desktop 1440 | `#/products/:slug` · Detail.svelte | exact resolver | **partial** · H/R · missing key rejected; UI clears incompatible descendant and disables Add. |
| 954:3043 | Product detail / Missing Selection / Mobile 390 | `#/products/:slug` · Detail.svelte | exact resolver | **partial** · H/R · missing key rejected; UI clears incompatible descendant and disables Add. |
| 954:3168 | Product detail / Out of Stock / Desktop 1440 | `#/products/:slug` · Detail.svelte | POST /cart/eligibility + inventory, separate from catalog | **partial** · H/L · sold-out SKU remains visible, Add disabled. |
| 954:3311 | Product detail / Out of Stock / Mobile 390 | `#/products/:slug` · Detail.svelte | POST /cart/eligibility + inventory, separate from catalog | **partial** · H/L · sold-out SKU remains visible, Add disabled. |
| 954:3438 | Product detail / Purchase Limit / Desktop 1440 | `#/products/:slug` · Detail.svelte | POST /cart/eligibility | **partial** · H · 99-unit cap; quantity stepper reflects cart contents. Per-campaign product-specific cap not supported. |
| 954:3581 | Product detail / Purchase Limit / Mobile 390 | `#/products/:slug` · Detail.svelte | POST /cart/eligibility | **partial** · H · 99-unit cap; quantity stepper reflects cart contents. Per-campaign product-specific cap not supported. |
| 954:3708 | Browse / Product tile / Unavailable / Desktop 1440 | `#/catalog` · ProductCard.svelte | POST /cart/eligibility | **partial** · H · unavailable SKU and out-of-stock advisory; browser tile state not individually captured. |
| 954:3863 | Browse / Product tile / Unavailable / Mobile 390 | `#/catalog` · ProductCard.svelte | POST /cart/eligibility | **partial** · H · unavailable SKU and out-of-stock advisory; browser tile state not individually captured. |
| 957:3969 | Browse / Product tile / Direct add / Default / Desktop 1440 | `#/catalog` · ProductCard.svelte | GET /catalog/products (variant_count) + /cart/eligibility | **partial** · L · eligible single-SKU tile has Add action. |
| 957:4127 | Browse / Product tile / Direct add / Default / Mobile 390 | `#/catalog` · ProductCard.svelte | GET /catalog/products (variant_count) + /cart/eligibility | **partial** · L · eligible single-SKU tile has Add action. |
| 957:4216 | Browse / Product tile / Direct add / Hover / Desktop 1440 | `#/catalog` · ProductCard.svelte | Client :hover for eligible direct add | **partial** · CSS implemented; reference missing. |
| 957:4374 | Browse / Product tile / Direct add / Hover / Mobile 390 | `#/catalog` · ProductCard.svelte | Client :hover for eligible direct add | **partial** · CSS implemented; reference missing. |
| 957:4463 | Browse / Product tile / Direct add / Focus / Desktop 1440 | `#/catalog` · ProductCard.svelte | Client :focus-visible for eligible direct add | **partial** · Keyboard CSS implemented; reference missing. |
| 957:4621 | Browse / Product tile / Direct add / Focus / Mobile 390 | `#/catalog` · ProductCard.svelte | Client :focus-visible for eligible direct add | **partial** · Keyboard CSS implemented; reference missing. |
| 961:4742 | Browse / Merchandising coverage / Authoritative Flash Sale / Desktop 1440 | `#/catalog` · ProductCard.svelte | Promotions P001: no campaign-type evidence | **open** · OPEN: no authoritative Flash Sale contract exists in P001; ordinary discounts never show campaign urgency. |
| 961:4897 | Browse / Merchandising coverage / Authoritative Flash Sale / Mobile 390 | `#/catalog` · ProductCard.svelte | Promotions P001: no campaign-type evidence | **open** · OPEN: no authoritative Flash Sale contract exists in P001; ordinary discounts never show campaign urgency. |
| 1057:1069 | Browse / Promotions / Automatic discount / Desktop 1440 | `#/catalog` · ProductCard.svelte | POST /promotions/catalog-prices | **partial** · L · seeded automatic 10% displays real base/effective price. |
| 1057:1232 | Browse / Promotions / Automatic discount / Mobile 390 | `#/catalog` · ProductCard.svelte | POST /promotions/catalog-prices | **partial** · L · seeded automatic 10% displays real base/effective price. |
| 952:874 | Product detail / Add to cart / Pending / Desktop 1440 | `#/products/:slug` · Detail.svelte | resolve + cart/eligibility | **partial** · Locks controls until authoritative resolution/advisory completes. No frame-specific capture. |
| 952:1003 | Product detail / Add to cart / Pending / Mobile 390 | `#/products/:slug` · Detail.svelte | resolve + cart/eligibility | **partial** · Locks controls until authoritative resolution/advisory completes. No frame-specific capture. |
| 952:1116 | Product detail / Add to cart / Success / Desktop 1440 | `#/products/:slug` · Detail.svelte | resolve + cart/eligibility + shared cart store | **partial** · M/L · exact variant and qty persisted. |
| 952:1245 | Product detail / Add to cart / Success / Mobile 390 | `#/products/:slug` · Detail.svelte | resolve + cart/eligibility + shared cart store | **partial** · M/L · exact variant and qty persisted. |
| 952:1358 | Product detail / Add to cart / Error / Desktop 1440 | `#/products/:slug` · Detail.svelte | resolve + cart/eligibility | **partial** · Errors surfaced, immutable pending choice, no invented success. Explicit error-state capture pending. |
| 952:1487 | Product detail / Add to cart / Error / Mobile 390 | `#/products/:slug` · Detail.svelte | resolve + cart/eligibility | **partial** · Errors surfaced, immutable pending choice, no invented success. Explicit error-state capture pending. |

## Running the checks

Use a disposable local PostgreSQL database with migrations applied, the real HTTP server and Redis. Do not seed a deployed store. For R run `cargo test --locked catalog_public::tests`; for H run `python3 backend/tests/catalog_public_acceptance.py` with `GRIP_TEST_API`, local `DATABASE_URL`, and local `psql` credentials. H modifies its disposable database. Seed a **different fresh database** for L using `python3 backend/tests/catalog_browser_seed.py`. Start Vite in `VITE_API_MODE=live` with its same-origin proxy targeted at the real API. From frontend, `GRIP_BASE_URL=http://127.0.0.1:5173 node tests/storefront-live.cjs`. M expects a Vite fixture-mode server with `node tests/storefront-browser.cjs`, and optionally `GRIP_EVIDENCE_DIR` to write updated screenshots. Both browser scripts require Playwright and a compatible browser (`CHROMIUM_PATH` optional). `npm test` includes the module's two deterministic fixture tests.
