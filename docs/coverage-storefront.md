# Catalog Public traceability

**Scope:** Shopper-facing read model, Browse, PDP and handoff. Catalog Admin, order writes, stock ledgers, promotion authoring, reviews moderation and B2B intake belong to their modules. Do not infer full SRS coverage from a passing smoke test. Full source diagrams and audited requirements are in [srs/catalog](srs/catalog/).

## Evidence key

- **R**: four Rust unit tests in `backend/src/catalog_public.rs` (canonical lengths/labels, completeness, compatibility, ambiguity).
- **H**: `backend/tests/catalog_public_acceptance.py`, HTTP against Axum with fresh real PostgreSQL 17 and Redis; nonpublic lifecycle/stock and commerce advisory exercised separately. Database mutations are guarded to a disposable local `grip_test` only.
- **M**: `frontend/tests/storefront-browser.cjs`, Playwright actual Chromium at 390px and 1440px in fixture mode. Eight y-anchors matched 390px source to within 2px. Tests check responsive overflow, filters, a 4-piece SKU × quantity two, search, missing slug and console. `frontend/tests/storefront-domain.test.mjs` adds two fixture logic tests.
- **L**: `frontend/tests/storefront-live.cjs`, real seeded PG/Axum + same-origin Vite + Chromium; see execution instructions below. `backend/tests/catalog_browser_seed.py` guards against non-test DBs.
- **T**: `backend/tests/catalog_dimensions_acceptance.py`, real integrated PostgreSQL/Redis/Axum staff+public, opt-in typed dimensions and generation, lifecycle, typed technical values, gallery, exact stable selection and scoped refs. `frontend/tests/storefront-typed.cjs` real browser verifies typed radios and pack/qty distinction.
- “Verified” below is limited to the particular claimed behavior. “Partial” includes a missing check, data contract, broader acceptance path, or exact visual reference. A frame's functioning state is not a pixel-certification.
- Only Figma frame 864:4562 provided its rich context and screenshot before read quota exhausted. Source metadata covered all 42 frames. [QA images](evidence/storefront/) include the limited-resolution original for mobile Browse and actual desktop/mobile renders plus focused crops under states/. The four photos are optimized source WebP (same dimensions, quality 94, mean channel delta 1–1.7/255); exact original PNGs used during comparison and kept separately. To certify parity we need reference exports and original assets for the remaining frames, a full design catalog for representative two-row/42-product states, and screenshot comparison at each frame size.

## Catalog domain/SRS IDs

| SRS ID | Implemented surface and authority | Test/evidence and status |
|---|---|---|
| BR-003 / PUBLIC-001 | Browse → `GET /catalog/products`. Published product models only; same-model SKUs not listed separately. | **Verified read behavior**, H: 3 models, two pages, excluded draft/non-sale-ready. Admin writes tracked separately. |
| BR-004 / PUBLIC-002 | PDP → `GET /catalog/products/:slug`; unique `products.slug`, explicit default price/SKU. | **Verified read behavior**, H: lookup follows unique slug, opaque ID not a fallback. Administrative immutability not certified here. |
| BR-006 | PDP → complete finish/size/pack; compatible set computed by read service. | **Verified typed read/write behavior** T: ordered explicit arbitrary definitions, exact normalized option sets; legacy three named fields remain backward compatible. |
| BR-007 / PUBLIC-004 / PUBLIC-005 | Resolver → exact identity, normalized physical lengths, case/space trimming; reject ambiguous identities. | **Verified** T: canonical sorted definition codes and text/numeric/enum/master keys; same-model unique combinations. |
| BR-009 / PUBLIC-003 | Active eligible SKU with positive VND price and exact semantic key shape. Active alone is insufficient. | **Verified fixed-schema read behavior**, H: active/discontinued and zero-price exclusions; stock is not a filter. General admin vocab remains separate. |
| BR-010 / PUBLIC-002 / PUBLIC-003 | Explicit `products.default_variant_id` FK drives displayed SKU and amount. | **Verified public behavior**, H/M. No implicit cheapest/first fallback. |
| BR-011 / PUBLIC-007 | Ordered media and variant assignments use composite FKs; primary variant photo overrides product photo. | **Verified projection**, H: distinct photo and product fallback, one product's media only. Only one genuine media seed per model is supplied. |
| BR-016 / PUBLIC-001–008 | Catalog public DTOs exclude stock/warehouse/order/purchase-limit/warranty state. Advisory deliberately lives in a separate Cart route. | **Verified tested H read predicates**, not all upstream acceptance features. See independently enumerated scenarios below. |
| PUBLIC-006 | Compatible option enumeration derives from visible sale-ready variants with ordered dimensions (finish/size/pack). | **Verified** T: compatible typed dimensions/options and source order; inactive and incompatible excluded. |
| PUBLIC-008 | Exclusion of private operational fields, exact public resolution and ready data. | **Verified read behaviors** H/T; original accepted feature retrieved from source, local tests exercise corresponding HTTP behavior, not a Cucumber runner. |
| P001 (Promotions) | List + PDP → independent per-SKU automatic quote. Regular/offer separate; strict no coupon/Flash Sale inference. | **Verified listing integration** L. Quoting/checking out uses Commerce's authoritative endpoint; no flash campaign type in P001. |
| P003 (Business Solutions) | PDP links to `#/business/new?type=order&source=product` with actual product/variant/qty only for bulk context. | **Verified link activation** L; full intake/proposal/order ownership remains Business Solutions. |
| Catalog §22, PUBLIC-001 | Deterministic paged models and honest subset/total. | H: sorted reliable tie-breakers + has_more; **verified**. |
| Catalog §22, PUBLIC-002 | Detail for stable slug; no public Draft detail. | H: approved visibility and explicit slug path; **verified**. |
| Catalog §22, PUBLIC-003 | Eligible public SKU+default, invalid default not public. | H: zero price/inactive branches; **verified**. |
| Catalog §22, PUBLIC-004 | Exact selected dimensions only. | R/H complete/extra/missing/human labels; **verified on implemented vocabulary**. |
| Catalog §22, PUBLIC-005 | Canonical numeric representation. | R/H: 1000 mm, 100 cm and 1 m resolve identically; typed scope tested in T. |
| Catalog §22, PUBLIC-007 | Scoped media projection. | H assignment, ordered primary/fallback, **verified**. |
| §§53–55 Browse/PDP/Configuration walks | Mobile/desktop browse, real cart add, full exact SKU state, live availability, delivery/pickup, qty separate from pack. | M/L/H/T exercised; **partial** due visual differences, original dataset unavailable. |
| §§56–59 Visual evidence and final gate | Header (foundation), category/bridge, controls, results, continuation, recommendations, PDP and cart. | **Partial/open**: M checks 8 anchors; several source-specific states await original frames, photographs/curated information/complete design content. No invented 42-result inventory, dimensions or reviews. |

## Figma frame ledger

All rows except 864:4562 have metadata only. “Partial” refers to implementation + tests, not a verified visual match.

| Figma node | Frame/state | App route/component | API/storage | Evidence / status |
|---|---|---|---|---|
| 864:4561 | Browse / Loaded / Desktop 1440 | `#/catalog` · Browse.svelte | GET /catalog/products; catalog_product_media | **partial** · M · filters/read images and eight 390px source y-anchors; desktop reflow. |
| 864:4562 | Browse / Loaded / Mobile 390 | `#/catalog` · Browse.svelte | GET /catalog/products; catalog_product_media | **partial** · M · eight source anchors match (0px delta in current render); actual content differs, no full-image pixel equality. |
| 864:4563 | Product detail / Default Variant / Desktop 1440 | `#/products/:slug` · Detail.svelte | GET /catalog/products/:slug; products.default_variant_id | **partial** · H · explicit default; M · selected finish,size,pack; L · default SKU in live. |
| 864:4564 | Product detail / Default Variant / Mobile 390 | `#/products/:slug` · Detail.svelte | GET /catalog/products/:slug; products.default_variant_id | **partial** · H · explicit default; M · selected finish,size,pack; L · default SKU in live. |
| 864:4565 | Product detail / Selection resolved / Automatic discount / Mobile 390 | `#/products/:slug` · Detail.svelte | POST /catalog/products/:slug/resolve + /promotions/catalog-prices | **partial** · H · exact resolver; L · automatic pricing on tile. PDP effective price calls real per-SKU offer projection; not exact frame screenshot. |
| 864:4566 | Product detail / Selection resolved / Automatic discount / Desktop 1440 | `#/products/:slug` · Detail.svelte | POST /catalog/products/:slug/resolve + /promotions/catalog-prices | **partial** · H · exact resolver; L · automatic pricing on tile. PDP effective price calls real per-SKU offer projection; not exact frame screenshot. |
| 867:7203 | Product detail / Selection unavailable / Desktop 1440 | `#/products/:slug` · Detail.svelte | POST /catalog/products/:slug/resolve | **partial** · R/H · invalid combinations and excluded inactive SKU; no canonical screenshot. |
| 867:7284 | Product detail / Selection unavailable / Mobile 390 | `#/products/:slug` · Detail.svelte | POST /catalog/products/:slug/resolve | **partial** · R/H · invalid combinations and excluded inactive SKU; no canonical screenshot. |
| 924:112 | Browse / Filter applied / Group expanded / Desktop 1440 | `#/catalog` · Browse.svelte + Filters.svelte | GET /catalog/products?max_price= | **partial** · M/H · filter/price; desktop expanded reference missing. |
| 924:243 | Browse / Filter open / Mobile 390 | `#/catalog` · Browse.svelte + Filters.svelte | GET /catalog/products | **partial** · M · open mobile filter and apply. |
| 952:1600 | Browse / Product tile / Direct add / Success / Desktop 1440 | `#/catalog` · ProductCard.svelte | POST /cart/eligibility + /catalog/products/:slug/resolve | **partial** · L · single sellable SKU adds to cart; no reference. |
| 952:1733 | Browse / Product tile / Direct add / Success / Mobile 390 | `#/catalog` · ProductCard.svelte | POST /cart/eligibility + /catalog/products/:slug/resolve | **partial** · L · single sellable SKU adds to cart; no reference. |
| 952:1803 | Browse / Product tile / Requires options / Desktop 1440 | `#/catalog` · ProductCard.svelte | GET /catalog/products (variant_count) | **partial** · M/L · multi-SKU model navigates to PDP; no arbitrary selection. |
| 952:1936 | Browse / Product tile / Requires options / Mobile 390 | `#/catalog` · ProductCard.svelte | GET /catalog/products (variant_count) | **partial** · M/L · multi-SKU model navigates to PDP; no arbitrary selection. |
| 952:2006 | Browse / Product tile / Pending / Desktop 1440 | `#/catalog` · ProductCard.svelte | resolver + advisory | **partial** · Disables submit in-flight. Actual pending capture `states/tile-direct-pending.png`; no source comparison. |
| 952:2139 | Browse / Product tile / Pending / Mobile 390 | `#/catalog` · ProductCard.svelte | resolver + advisory | **partial** · Disables submit in-flight. Actual pending capture `states/tile-direct-pending.png`; no source comparison. |
| 952:2209 | Browse / Product tile / Error / Desktop 1440 | `#/catalog` · ProductCard.svelte | resolver + advisory | **partial** · Retry available after error. Actual error capture `states/tile-direct-error.png`; no source comparison. |
| 952:2342 | Browse / Product tile / Error / Mobile 390 | `#/catalog` · ProductCard.svelte | resolver + advisory | **partial** · Retry available after error. Actual error capture `states/tile-direct-error.png`; no source comparison. |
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
| 957:4463 | Browse / Product tile / Direct add / Focus / Desktop 1440 | `#/catalog` · ProductCard.svelte | Client :focus-visible for eligible direct add | **partial** · Keyboard CSS and actual focus crop `states/tile-direct-focus.png`; reference missing. |
| 957:4621 | Browse / Product tile / Direct add / Focus / Mobile 390 | `#/catalog` · ProductCard.svelte | Client :focus-visible for eligible direct add | **partial** · Keyboard CSS and actual focus crop `states/tile-direct-focus.png`; reference missing. |
| 961:4742 | Browse / Merchandising coverage / Authoritative Flash Sale / Desktop 1440 | `#/catalog` · ProductCard.svelte | Promotions P001: no campaign-type evidence | **open** · OPEN: no authoritative Flash Sale contract exists in P001; ordinary discounts never show campaign urgency. |
| 961:4897 | Browse / Merchandising coverage / Authoritative Flash Sale / Mobile 390 | `#/catalog` · ProductCard.svelte | Promotions P001: no campaign-type evidence | **open** · OPEN: no authoritative Flash Sale contract exists in P001; ordinary discounts never show campaign urgency. |
| 1057:1069 | Browse / Promotions / Automatic discount / Desktop 1440 | `#/catalog` · ProductCard.svelte | POST /promotions/catalog-prices | **partial** · L · seeded automatic 10% displays real base/effective price. |
| 1057:1232 | Browse / Promotions / Automatic discount / Mobile 390 | `#/catalog` · ProductCard.svelte | POST /promotions/catalog-prices | **partial** · L · seeded automatic 10% displays real base/effective price. |
| 952:874 | Product detail / Add to cart / Pending / Desktop 1440 | `#/products/:slug` · Detail.svelte | resolve + cart/eligibility | **partial** · Locks controls until authoritative resolution/advisory completes. Actual pending capture `states/pdp-cart-pending.png`; no source comparison. |
| 952:1003 | Product detail / Add to cart / Pending / Mobile 390 | `#/products/:slug` · Detail.svelte | resolve + cart/eligibility | **partial** · Locks controls until authoritative resolution/advisory completes. Actual pending capture `states/pdp-cart-pending.png`; no source comparison. |
| 952:1116 | Product detail / Add to cart / Success / Desktop 1440 | `#/products/:slug` · Detail.svelte | resolve + cart/eligibility + shared cart store | **partial** · M/L · exact variant and qty persisted. |
| 952:1245 | Product detail / Add to cart / Success / Mobile 390 | `#/products/:slug` · Detail.svelte | resolve + cart/eligibility + shared cart store | **partial** · M/L · exact variant and qty persisted. |
| 952:1358 | Product detail / Add to cart / Error / Desktop 1440 | `#/products/:slug` · Detail.svelte | resolve + cart/eligibility | **partial** · Errors surfaced, immutable pending choice, no invented success. Actual error capture `states/pdp-cart-error.png`; no source comparison. |
| 952:1487 | Product detail / Add to cart / Error / Mobile 390 | `#/products/:slug` · Detail.svelte | resolve + cart/eligibility | **partial** · Errors surfaced, immutable pending choice, no invented success. Actual error capture `states/pdp-cart-error.png`; no source comparison. |

## Running the checks

Use a disposable local PostgreSQL database with migrations applied, the real HTTP server and Redis. Do not seed a deployed store. For R run `cargo test --locked catalog_public::tests`; for H run `python3 backend/tests/catalog_public_acceptance.py` with `GRIP_TEST_API`, local `DATABASE_URL`, and local `psql` credentials. H modifies its disposable database. Seed a **different fresh database** for L using `python3 backend/tests/catalog_browser_seed.py`. Start Vite in `VITE_API_MODE=live` with its same-origin proxy targeted at the real API. From frontend, `GRIP_BASE_URL=http://127.0.0.1:5173 node tests/storefront-live.cjs`. M expects a Vite fixture-mode server with `node tests/storefront-browser.cjs`, and optionally `GRIP_EVIDENCE_DIR` to write updated screenshots. Both browser scripts require Playwright and a compatible browser (`CHROMIUM_PATH` optional). `npm test` includes the module's two deterministic fixture tests.

## Accepted upstream scenario ledger (exact feature IDs)

Provenance: user-supplied `vhwg06/grip-store`, commit `924e743`, `test/modules/catalog/{public-query,variant,variant-generation,product-model,product-preview,bulk-variant}/behavior.feature`; read-only copies [reference-tests/catalog](reference-tests/catalog/). Each row links local HTTP/browser behavior, not a claimed execution of upstream Gherkin bindings.

| Exact scenario ID | Implementation / evidence | Verified scope |
|---|---|---|
| SC-GREEN-PUBLIC-001 | List public ready models, H | Passed seeded visibility incl inactive price/default; discontinuation branch explicit. |
| SC-GREEN-PUBLIC-002 | Stable slug, ordered media/config, typed technical T/H | Passed; technical and fixed values shopper-safe. |
| SC-GREEN-PUBLIC-003 | Explicit default T, typed browser + H | Passed; selected radio/price/SKU/media from selected default. |
| SC-GREEN-PUBLIC-004 | Resolver T/H | Passed exact typed/legacy and malformed selection. |
| SC-GREEN-PUBLIC-005 | Numeric equivalents T/R/H | Passed 100 cm vs 1000 mm, 20 cm vs 200 mm equivalent domain. |
| SC-GREEN-PUBLIC-006 | Typed option compatibility T | Passed selected finish narrows size, inactive exclusion and allowed order. |
| SC-GREEN-PUBLIC-007 | Composite ordered media T/H | Passed priority and fallback. |
| SC-GREEN-PUBLIC-008 | Server paging/category filter H | Passed distinct category test + limit/query; dynamic category selection route wired. |
| SC-GREEN-VARIANT-001 | Typed schema version + definition scope T | Passed ordered choices and explicit duplicate error. |
| SC-GREEN-VARIANT-002 | Typed create + resolver | Passed missing/unexpected; additional explicit manual branch test. |
| SC-GREEN-VARIANT-003 | typed exact | Partial: inactive reference error implementation not independently tested. |
| SC-GREEN-VARIANT-004 | Schema immutable when typed tuple exists; compatible additions | Partial: removal/structural locks tested; reorder/addition regression expands. |
| SC-GREEN-VARIANT-005 | canonical trimmed text identity Rust + T | Partial exact text duplicate manual check; sorting/space/case unit tested. |
| SC-GREEN-VARIANT-006 | canonical typed unit identity T | Passed equivalent create rejected, stable ordering. |
| SC-GREEN-VARIANT-007 | Technical scope 0421 + T | Passed distinct typed values, rejected technical data on dimensions. |
| SC-GREEN-VARIANT-008 | Normalized SKU writes + 0422 | Passed normalized duplicate reserved among typed writes; global normalized index added. Historical seed spelling retained. |
| SC-GREEN-VARIANT-009 | Active predicate vs positive price | Partial zero-price hiding tested; explicit activation-before-price scenario untested. |
| SC-GREEN-VARIANT-010 | Guard default replacement T | Passed reject without replacement, then selected replacement. |
| SC-GREEN-VARIANT-011 | Typed Pack as dimension + fixed pack inheritance | Partial: Pack dimensional stable UUID verified; fixed Pack inheritance not independently tested. Cart quantity separate. |
| SC-GREEN-VARIANT-012 | Gallery assignment scoped by composite FK + T | Passed foreign/missing image rejected and exact variant primary used. |
| SC-GREEN-VARIANT-013 | Typed inactivation read/write, immutable SKU T | Partial: retained identity configured but full admin history/duplicate reserve assertion pending. |
| SC-GREEN-GENERATION-001 | Cartesian preview T | Passed 4 candidates, no writes. |
| SC-GREEN-GENERATION-002 | existing generation rows | Partial: exact known classification is present; direct preview assertion pending. |
| SC-GREEN-GENERATION-003 | 100 warning boundary, Rust/T | Passed 100 and >100 behavior. |
| SC-GREEN-GENERATION-004 | hard 1000 limit Rust/T | Passed over limit. |
| SC-GREEN-GENERATION-005 | Selected subset T | Passed selected only, inactive rows. |
| SC-GREEN-GENERATION-006 | Idempotent retries T | Passed stale retry of already generated identity. |
| SC-GREEN-GENERATION-007 | Mixed batch T | Passed invalid item failed with semantic error independently. |
| SC-GREEN-GENERATION-008 | 500 max persisted batch T | Passed 506 initial rejection and 499 existing + 2 added rejected atomically. |
| SC-GREEN-MODEL-003 | Fixed/dimension/technical cross-scope trigger + typed guard | Passed scope conflicts on technical; reverse admin fixed guard owned Admin. |
| SC-GREEN-MODEL-005 | gallery list/update/rank T | Partial: ordered gallery and variant primary; switching product primary check pending. |
| SC-GREEN-MODEL-006/007/008/012/016 | Core product revision and publication | T passes valid typed publish via actual core API. Remaining semantic readiness/commands tracked by backend/admin. |
| SC-GREEN-BULK-001–005 | Staff bulk operations | Partial: Admin implements per-row price/status and media UI; see Admin matrix; bulk pack reassignment intentionally not fabricated. |
| SC-GREEN-PREVIEW-001–004 | Draft preview | Passed private staff-only preview, explicit default, ordered typed fields and media, separate typed technical values; draft remained not public. |
