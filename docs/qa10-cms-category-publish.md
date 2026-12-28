# R14 CMS-CATEGORY-PUBLISH developer repair

Frozen R13 base `62817142841b09a52be9623484fde964145579b5`. Independently reported G46/CNT-BLK-004/CNT-ADM-EDT-005: valid current category selected in article, private preview canonical `#/catalog?category=bench`, then Publish returned 422. Root authorized synthetic isolated CMS publish only.

## Cause and repair
Existing storefront maps public category label `Ghế băng` to route key `bench` (likewise `Ghế sofa` to `sofa`); Content picker stored that route key but backend compared it directly to raw `products.category`. New shared Catalog category query preserves the exact existing public `/catalog/categories` semantics; Content asks for the active-reference subset of that same current public projection. Content publish and scheduled revalidation resolve canonical route key or legacy label against that subset. No category guard removed; missing/inactive rejected, no stale snapshots published, no migration or production contact. New public `GET /content-categories` exposes only key/label pairs for valid current destinations. Picker, validation, private preview and public article use the same projection; invalid destinations warn in editor/preview and omit broken actionable link for guests. Existing published Catalog products in deactivated category retain public Catalog visibility as before. Canonical CTA remains `#/catalog?category=bench`. All-category CTA remains `#/catalog`.

Canonical SRS Content §9 CNT-CAT-001 through 004, §18 CNT-ADM-EDT-005/006, §19 CNT-ADM-PRV-001; use typed Catalog identifiers, native picker, current projection, graceful missing-reference degradation, private preview and validation prior to publication.

## Actual isolated developer tests
- Rust package built from exact R13 with scoped edits, 24/24 passed including route-key/label unit test.
- `backend/tests/content_category_acceptance.py`, fresh local PostgreSQL/Redis, exit 0:
```
PASS CMS category canonical key and legacy name, private/public snapshots, missing/inactive guards and scheduled revalidation, other block validation, unchanged Catalog visibility
```
- Svelte 0 errors/0 warnings; exact R13 Content domain tests 6/6 passed.
- Actual Vite + Chromium `frontend/tests/admin-content-category-browser.cjs` (ordinary native article editor, separate anonymous 390px guest, synthetic isolated fixture only), exit 0:
```
PASS G46 native article block authoring/reorder/media/product/category, private preview, HTTP200 publish, anonymous read & canonical browse CTA, inactive warning/omission and recovery
```
Exact frozen R13 existing Content regression replay also passed on fresh isolated R14 runtime, without changing the existing test files:
- `backend/tests/content_acceptance.py` blob `115ef977e5627bab43c3e88c99de33d2ead17d71`, exit 0: guarded CMS, private draft, controlled taxonomy, bounded upload/live-only media, revisions/slug, public snapshot, product and related refs, curation, scheduled revisions/cancel/expiry/archive.
- `frontend/tests/live-content.py` blob `649d88b54f045463164bf979811a0ab6dd966ffd`, exit 0: actual native live Svelte/Rust/PostgreSQL/Redis browser, guest denial, private draft/media, publish/archive and separate anonymous mobile visitor. No independent QA pass or Figma fidelity claim; frozen R13 and independent QA evidence untouched.

## Integrated R14 developer harness correction
The first combined run failed `1 !== 0` immediately after clicking the Catalog CTA, deactivating Category and navigating back. Reproduced exact line in integrated runtime: direct current category API gave `[]`, but old article link was still present. The original test waited only for hash URL and product name; that product card was already rendered in the article, so this allowed the return navigation before the Catalog route actually mounted. A diagnostic requiring the real Catalog-specific heading/grid and detached article observed a fresh HTTP 200 Content category response `[]` on return, then the actual CTA was absent and preview warning/recovery succeeded. This distinguishes the test's aborted navigation from actual persisted stale data. The test now requires that complete ordinary route, public endpoint response and bounded hidden state followed by zero DOM count; no application source changed, no assertion weakened. Two additional fresh isolated integrated R14 Chromium runs both exited 0 with the exact same G46 PASS line. Full error stack is emitted on future failure. Independent QA remains separate.
