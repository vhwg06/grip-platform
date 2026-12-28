# R16 Engagement visual QA, verified native Hien originals (14)

Frozen actual candidate ded992fde9768f2d2f95fbea86906d7ed577a2f4. Source comparison only to 14 user-provided direct native SVG frame rasters with strict node/dimension/hash provenance (metadata recorded; no source or reference images uploaded to GitHub). Actual Chromium at 1440×980 and 390×1120. Actual normal seeded synthetic products Mộc/Noma and QA own customer; no checkout/order/review authoring, no external share, no injected failures or implementation/source/DB/dev test inspection. **Not pixel-perfect; do not compare unmatched state as same-state pixels.** Design vs functional verdict separate.

## Node-level disposition

| Source node | Native frame | Disposition |
|---|---|---|
| 1005:10589 | Save signed out desktop 320×220 | Entry gap: actual three Browse product cards have no per-card visible Save at rest or hover/focus. State cannot be invoked normally. No pixel comparison. |
| 1005:10596 | Save return after auth desktop 320×220 | Same prerequisite gap; not directly reachable from listing. |
| 1015:11293 | Save failure desktop 320×220 | Unmatched: listing Save entry absent and no authorized ordinary failure fixture. |
| 1005:10603 | Save signed out mobile 342×144 | Entry gap: no per-card visible Save on Browse. |
| 1005:10609 | Save return after auth mobile 342×144 | Same prerequisite gap. |
| 1015:11294 | Save failure mobile 342×180 | Unmatched: listing entry and ordinary failure fixture absent. |
| 1005:10615 | PDP Save signed out desktop 320×230 | Compared action/state: visual mismatch. Click actual PDP Save immediately routes whole viewport to account sign-in form, rather than compact warm contextual "Đăng nhập để lưu" card/stated product-return context. Normal authentication semantics still work. |
| 1005:10622 | PDP Save return after auth desktop 320×230 | Compared returned state: visual mismatch. Same product restored/saved, but actual only outlined "Đã lưu" and unboxed green "Đã lưu lựa chọn." below support link; no original compact titled contextual status or paired "Đổi danh sách" CTA. |
| 1015:11295 | PDP Save failure desktop 320×230 | Unmatched: no legitimate failure observed or supplied; no fabricated state. |
| 1005:10629 | PDP Save signed out mobile 350×144 | Compared action/state visual mismatch, whole dedicated sign-in form replaces compact context card. Correct eventual product return. |
| 1005:10635 | PDP Save return after auth mobile 350×144 | Compared returned state visual mismatch. Actual page returns then scrolling to action reveals outlined saved button (90.2×48) beside Add and loose green one-line feedback, no original compact title/status/pair of list controls. Functional save succeeds. |
| 1015:11296 | PDP Save failure mobile 350×180 | Unmatched: no ordinary authorized failure fixture. |
| 1001:9456 | Saved Lists Hub default desktop 1440×980 | Compared representative same-product/same-list structure: visual mismatch. Both exact visible model names and two named lists created normally. Original image cards and warm rounded sidebar, actual plain text-only two-column product blocks/full-width Add, white square sidebar; sidebar approx original x48/w320 versus actual x63/w240, content x448 vs x359. Counts (source 8/5/3 vs actual 2/0/0) are fixture differences, not defects. |
| 1001:9457 | Saved Lists Hub default mobile 390×1120 | Compared representative same-product/same-list structure visual mismatch. Original top-right create CTA, three vertically stacked list cards and one large image tile. Actual create below copy, compressed horizontal tab rail (Danh sách của tôi wraps multiple lines, third named list not initially visible), text-only item blocks with full-width Add and selectors. Same product/list names, differing counts excluded. |

Summary: **6 actual comparable action/screen states with structural visual differences; 4 listing signed-out/return states unmatched by missing visible entry; 4 failure frames unmatched by absent permitted failure fixture (two also lacking entry).** No exact pixel PASS asserted. No other direct Share/Compare/Review original among assigned 14; not assessed against absent reference.

## Shared actionable differences

1. **ENG-VIS-01 Saved hub product cards/responsive list rail.** Both native hub frames show photography-based Catalog cards and clear list navigation. R16 normal own account with Mộc/Noma and the two named lists renders text-only item blocks and different navigation/placement. Fix shared Saved card composition reusing canonical Catalog primitives and exact responsive list layout. SRS UX §10 says "Use canonical Catalog Product Card primitives"; visual issue independent of fixture counts or photos differing. Existing price/selection/list correctness not marked failed.
2. **ENG-VIS-02 PDP Save contextual state.** Exact four native signed-out/return states show compact save-specific prompt/status composition, action wording and after-auth change-list affordance. Real normal click goes directly into generic sign-in and returns to same PDP with save success, not those visible states. Implement design state presentation without breaking current origin/saving behavior. SRS ENG-SAV-001 contextual sign-in→return→complete save actually works; UX §6 calls change-list optional, so not promoted to a new functional failure.
3. **ENG-VIS-03 product-card Save affordance.** Actual Browse Mộc/Noma/Cella display product details links; no visible per-card Save at normal, desktop hover/focus, or mobile. Source distinguishes generic Save and PDP Save frames; ENG-CAT-003 allows Catalog invocation from card/detail, UX §5 recommends both. This is observed design/action-entry gap; no claim all routes or underlying Engagement Save API broken. Confirm intended placement with source/design owner then provide a normal card Save affordance to make four listing states testable.
4. Failure-state visual comparison needs ordinary legitimate naturally failed save fixture. Do not manufacture state/route or claim mismatch from unavailable state.

Raw actual metadata/screenshot hashes (no reference/source images) in first-state-metadata.json, named-hub-metadata.json, mobile-return-metadata.json. Source frame IDs/dims/SHA only in first-state metadata. Actual screenshots retained QA local for lead inspection; no private Library ID or source bytes archived.
