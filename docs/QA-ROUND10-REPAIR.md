# R14 scoped repair and developer gate

Base: frozen R13 `62817142841b09a52be9623484fde964145579b5`; private integration branch only, not main promotion.

## Scope
- Commerce: tested `066feef112180c8aef513b9d2775e2c8109de7dc`, desktop cart Coupon Applied layout based on native authorized design reference; focused header, applied strip, summary and action. Direct 1440 and responsive 390 behavior remains normal. No Figma raster bytes added; QA exact visual comparison remains separate, synthetic product data differs.
- CMS: exact category key/name resolution via current authorized public category data and eligible active reference. Canonical category references publish normally; unresolved/inactive validation retained. Current section CTA omitted with warning after category deactivation; history not fabricated. No migration or deployment.

## R14 integrated developer verification
- Rust locked all-targets 24/24, binary build succeeded.
- FE Svelte 0 errors/0 warnings; 49/49 test cases; live production build succeeded.
- All 20 existing isolated localhost HTTP suites passed, plus targeted CMS category acceptance (21/21): valid canonical and legacy category reference, private draft, public published read, missing/inactive rejection and scheduler revalidation, other block guards, unchanged Catalog visibility.
- Production static Chromium Coupon Applied invalid/apply/remove/reprice/next 1440 & 390 passed; expected scoped geometry, no overflow.
- Production static CMS independent developer smoke accepted valid category with local synthetic publish HTTP200, public read and canonical category navigation at 390 and 1440; invalid category HTTP422 and remains private. Read-only static catalog smoke also passed both widths.
- Native CMS authoring browser scenario uses actual reordering, media/product/category, private preview, valid and unavailable category visibility, recovery. Initial integration assertion hit a route-transition fixture race (product name already appears in article before Catalog mounted). Strengthened developer test requires actual Catalog route mount and grid, former Article unmount, fresh category projection response, then omitted CTA and warning. No product change for this test correction.

Runtime binaries:
- grip-api `a0101bf8500459ad7e47524429cdf396ae996583c03f4ddf1b7da2813f4da3e1`
- grip-provision `044076798f0d98367cb1f8517047218fe8c916add32cb076f47aad8c61ddb959`
- frontend aggregate SHA256 `2b3a4854192e41c9342cfa09c657f65dd23f15a42c019376864c66bff491f3a4`

All local instances used fresh disposable PostgreSQL17/Redis8 and Chromium158, synthetic roles, no real commerce, production publishing, shipment, external email or public deployment. Separate opaque independent QA launcher and canonical spec-only bundle retained. Developer verification is not independent QA acceptance or 100% SRS/Figma certification.

Final CMS worker HEAD `459556631c2feeb0d235b2defa614d5b9f8e9609`. Hardened developer browser test passed two fresh integrated runtime runs, plus diagnostic: actual Browse mounted, fresh category HTTP200 excludes deactivated reference, CTA disappears, preview warns and reactivation recovers. Product source unchanged after full FE/Rust/HTTP/static results.
