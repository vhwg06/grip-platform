# Catalog Admin and Content — frozen acceptance handoff (Wave26)

**Product target:** `8df2b85c9c50d83adae19d814e14fe5739c9fddd` (tree `87478710646d4473e99ec2408971c1fdc71ce63a`). **At handoff: current exact independent browser/API acceptance and direct Figma comparison UNTESTED. Scoped current developer CI with real PostgreSQL/Redis HTTP is PASS; individual feature/migration acceptance remains unverified.** This is a prioritized handoff, not a test run, release approval, or score. Do not transfer a PASS between product SHAs.

## Authority and evidence, kept separate

- Pinned upstream SRS `vhwg06/grip-store@924e743193d7d2b0eb4e9253d05fc4c4542243db`: [Catalog §8–24 and BR/scenario inventory](srs/catalog/srs_001_product.md), [Content SRS](srs/Content/02-grip-content-srs.md), canonical features in [docs/reference-tests/catalog](reference-tests/catalog). [Admin](coverage-admin-srs.csv) and [Content](coverage-content-srs.csv) implementation ledgers are historical mappings, **not QA results on this target**.
- Fresh exact Wave26 developer verification reported: FE **284/284**, Svelte 0 errors/0 warnings, live-mode Vite production build PASS (375 modules), Rust check PASS, Rust **43/43**. No claim that a running product, migration, or dynamic SQL was exercised by these checks.
- Current exact `8df2b85c9c50d83adae19d814e14fe5739c9fddd`: GitHub Actions [#754](https://github.com/vhwg06/grip-platform/actions/runs/52875334927) **SUCCESS**. Exact commit/run association and successful scope, Frontend verification and Full API regression jobs checked; the fresh PostgreSQL/Redis HTTP step passed. Foundation/peer verified 19 named fresh-fixture HTTP suites plus extra sandbox-disabled check. This is scoped developer runtime regression evidence only, not independent black-box acceptance of every feature, migration or Figma state.
- Prior exact `274fb096e82606536b378b17e797565639e21351`: GitHub Actions [#743](https://github.com/vhwg06/grip-platform/actions/runs/52842811862) successful scope, Full API regression (including the real PostgreSQL/Redis HTTP suites step with fresh fixtures), and Frontend verification (check/test/build); scoped Rust job skipped in favor of full job. **Developer CI at prior SHA only**; not independent QA or complete SRS/Figma acceptance. No manual CI run or product action was performed for this handoff. Review newer exact-SHA CI separately.
- Historical exact **R33 `c92b00ed38fce00a33f18613f05e64d621698e65`**: [final Catalog ledger](https://github.com/vhwg06/grip-platform/blob/5a6d2ade05596955a7023d82d1a93af96f155d01/qa-evidence/release33/srs-matrix/CATALOG-62-FINAL.md) contains 62 canonical IDs, **60 strict PASS + 2 owner-approved alternatives** (MODEL007 physical nonpersistence unobservable, MODEL016 protective Given blocked), not 62 strict. Includes separately approved expected-rejection and one historical synthetic Order clause on that exact candidate. Neither authorization nor result rolls forward. This is not the denominator of all SRS.
- Historical exact **R34 `b5e8a012f880bf8f340f4a1f1ee02d06ebb57a03`**: [Content private-draft final](https://github.com/vhwg06/grip-platform/blob/25115e39e61bd91954ad4148f2678f5befe4bb81/qa-evidence/release34/content-draft/FINAL.md) 27 recorded bounded UI states, 24 Content HTTP observations; scoped Article draft/edit/order/picker/preview/privacy/duplicate slug; media-specific alt feedback PARTIAL, no publication/schedule/related positive fixture or full permission checks. R35 `33e888e8049f4cdae6386c75ac2c6025c84be3bc` [matrix](https://github.com/vhwg06/grip-platform/blob/b9da5cef6d39fc88e7665e94baefa82d94b664ed/qa-evidence/release35/srs-matrix/README.md) explicitly left Content image-alt lane open; no new Content PASS there.
- Historical exact **R21 `b00340ddda739608a66653c353ac2513c97e1221`**: [natural schedule](https://github.com/vhwg06/grip-platform/blob/8c61f7e50331ba7bb9382b1313f495fcefee5fb3/qa-evidence/release21/content-scheduled/FINAL.md) 9/9 scoped natural publish/unpublish/cancel, CNT-PUB-008 conditional unexercised; displayed timezone then does not prove today's stored-zone semantics. [Content chooser/current G46](https://github.com/vhwg06/grip-platform/blob/f409993d0e8793b7744620d08c5d51bcb0fea4ca/qa-evidence/release21/content-admin/REPORT.md) includes actual semantic chooser, scoped ordered synthetic publication/current product/category reference and Guide navigation. Not all Content clauses.
- Historical exact **R27 `a20557c7528235cfeb5a12195043c274e2069928`**: [Catalog rail](https://github.com/vhwg06/grip-platform/blob/45c466400983fed0d295cf2a8fffd524bd900083/qa-evidence/release27/admin-rail/FINAL.md) scoped saved rail/Pack/default/preview at 390/1440 (nodes 743:1257/744:1386), [Content chooser](https://github.com/vhwg06/grip-platform/blob/4ee143fe8a032aeec2b9bed9944598d566abbec4/qa-evidence/release27/content-chooser/FINAL.md) scoped chooser/empty card at 320/390/720/1440 (864:4359, 876:7502/7526). **Derived/cropped comparison only; known differences remain; no whole-frame pixel PASS.**

## Current independent acceptance queue — every group remains UNTESTED at target

Use original SRS for expected behavior, actual running browser/HTTP for results. Prioritize P0 integrity/privacy before P1 functional and P2 visual completeness; none are waived.

### Catalog / ProductModel

| Priority and pinned scenario IDs | Required current observations / why prioritized | Historic evidence (not inherited) |
|---|---|---|
| P0 MASTER001–008; MODEL001–003, 009, 012–015 | Reference hierarchy/order, uniqueness, immutable identity, inactive historic read vs denied new assignment; stable slug; scope conflicts; Draft→Active→Discontinued, stale revision refusal, unchanged state on rejection. Default inventory and reference screens below. | R33 Master/Model final 22 strict + 2 alternatives across 24. Expected-rejection supplement was scope-specific; don't force forbidden destructive tests. |
| P0 MODEL004–005, 006–008, 010–011, 016; VARIANT009–010, 012 | Literal separate Overall length (mm/cm equivalent, incompatible unit rejected), typed Fixed Number canon, warranty/Pack/media; current ordered gallery/primary, blocked readiness details, explicit default, last-sale-ready/primary guard, no operational-state leak. Wave19/20 measurements and typed normalization, Wave23 media changed; exact current runtime needed. MODEL007/MODEL016 retain strict/owner alternative distinction. | R33 exact historical ledger; R27 rail limited. |
| P0 VARIANT001–008, 011, 013; GENERATION001–008 | Dimension/value order edit preserves existing stable tuple/options/SKU; used value protection; typed numeric/enum identity, technical values not identity, Pack active/retired rules, preview only/selected generation, 100/1000 and persisted 500 boundary, mixed valid/invalid and idempotence; current inactive/history/SKU reservation. Wave22 ordering and earlier Pack guards need retest. | R33 exact 26 Variant/Generation/Bulk, including separate historical Order clause, no new order implied. |
| P0 BULK001–005 | Independent semantic operation results (updated/skipped/failed); price/status/default edits and partial outcomes must **not** overwrite stock or unrelated price/status fields; explicit stock edit separate; default/last guard, Pack and media ownership. Wave26 semantic payload/route-generation change especially needs current authorized observation. No actual commerce action or forced stale-stock setup without an isolated provisioned fixture. | R33 exact historic bulk; newer Wave26 developer tests only. |
| P1 PUBLIC001–008, PREVIEW001–004; Catalog §22 | Shopper-safe public projections, current default and exact resolution, ordered compatible options, unavailable selection, no implicit cheapest/first, Variant gallery own primary vs ProductModel fallback; private Draft Preview compare default/resolved/unavailable, configured-but-not-ready admin diagnostic distinct. Wave23/24 changed projection/selection; exact current 390/1440. Coordinate public scope with Storefront. | R33 exact historical Public/Preview 12 strict; R27 rail scoped preview. |

All 62 canonical IDs remain listed in the pinned features; normative clauses not represented by one Gherkin scenario also need disposition. Catalog Admin Promotions frames 1057:1327/1328 belong with Commerce's promotion requirements, not the 62 Catalog scenarios.

### CMS / Content

| Priority and pinned requirement/acceptance families | Required current observations / why prioritized | Historical scope only |
|---|---|---|
| P0 CNT-ADM-EDT-001–006, CNT-BLK-001–004, CNT-TAX-001–003, CNT-SEO-001/002, CNT-A11Y-001–003, CNT-MED-001/002; AS-01/04/05/14/21 | All three semantic types, ordinary save/edit/reorder/remove + cancel/readback, draft validation and precise per-field/block feedback incl media-alt, searchable canonical pickers, duplicate slug, controlled taxonomy, accessible heading/link/media. Published working edits must not change live snapshot **or public ordering** (Wave21); uncertainty/readback and errors/loading distinguish actual success. | R34 scoped Article draft, alt-specific PARTIAL, related-picker and other types untested; R21 chooser/G46. |
| P0 CNT-PUB-001–008, CNT-ARC-001/002, CNT-SEC-001–003, CNT-CUR-001–003; AS-03/06/07/08/15/16/20/22 | Private draft vs publish/update, scheduled publish/unpublish/cancel with separate status, saved original date/time/timezone across viewer zones (Wave25), natural due transitions, failed-before/due case only with authorized fixture, no false success/current live change; archive remains read-only not delete; curation published eligibility/order, permission behavior. | R21 natural schedule 9/9, failure conditional. R34 no publication/schedule/permission coverage. |
| P1 CNT-ADM-LST-001–003, CNT-DIS-001–005, CNT-TYPE-001–004; AS-14/15/16 | Inventory default active vs filtered/unpublished/archived/empty/search-no-result states; scheduled status, updated time, proper featured ordering and available/not featured; guest discovery/taxonomy and applicable search/featured integration. | R27 empty/chooser scoped; R34 one draft/empty public projection, positive published discovery not assessed on that candidate. |
| P1 CNT-ADM-PRV-001–003, CNT-CAT-001–005, CNT-REL-001–003, CNT-SEO-003, CNT-PUB-ART-001–003, CNT-PUB-GDE-001–003, CNT-PUB-LND-001–003; AS-02/09–13/17–19 | Actual private preview and normal public route exclusion; real published/current references, price change vs stale prose, graceful degraded product set/CTA/related, public eligibility, semantic types and reading hierarchy, canonical Save/Add/Guide downstream boundaries, SEO/index eligibility as applicable. No invented provider/service workflow. | R34 private preview/current existing catalog scoped; R21 valid publication, current category and Guide navigation; positive related/unavailable/current price change not inherited. |

For conditional content candidates (e.g. CNT-BLK-001 Text + media, optional contributor/social image, global search or Guide index where applicable), reconcile the accepted SRS contract; do not invent a new requirement or mark an unsupported conditional PASS.

## Figma acceptance targets

All **22 Catalog Admin + 64 Content = 86 canonical Screen/State IDs** below are direct source identities in [MASTER-FIGMA.csv](MASTER-FIGMA.csv) and the checked-in Figma source ([summary](../figma/SUMMARY.md), [manifest](../figma/meta/manifest.json), `figma/01-module-catalog-admin/`, `figma/03-module-content/`). The page-1 target is 514:557; Page 2 is excluded. Source availability is **not** direct same-state pixel parity. All current-target comparisons UNTESTED; use native width and matching frame height/composition (long-page frames may require full-page capture, not a taller browser viewport), preserving legitimate matching product/story/role/state/asset data. A 720-wide state is not a 1440 substitute, and a responsive extension is not a native frame. Record exact node/state/viewport/candidate, actual screenshot geometry and residuals separately from functional results.

### Catalog Admin — Product management

| Type / state (exact Figma name without viewport suffix) | Node ID and native frame size |
|---|---|
| Screen: Product list / Loaded | `742:1206` 1440×840 · `790:90` 390×1120 |
| Screen: Product workspace / Draft ready | `743:1257` 1440×2240 · `744:1386` 390×2260 |
| State: Product workspace / Draft without options | `744:1460` 1440×1636 · `790:92` 390×1790 |
| State: Publish readiness / Blocked | `744:1504` 1440×1040 · `790:93` 390×1220 |
| State: Product workspace / Preview open | `744:1545` 1440×960 · `790:94` 390×1200 |
| State: Product lifecycle / Active | `757:2139` 1440×1080 · `790:95` 390×1150 |
| State: Product lifecycle / Discontinued | `757:2162` 1440×880 · `790:96` 390×1150 |
| State: Product workspace / Preview resolved / Than 3 chỗ | `790:39` 1440×960 · `792:349` 390×1200 |
| State: Product workspace / Preview unavailable / Than 2 chỗ | `815:953` 1440×960 · `815:1000` 390×1200 |

### Catalog Admin — Catalog reference administration

| Type / state (exact Figma name without viewport suffix) | Node ID and native frame size |
|---|---|
| Screen: Catalog references / Loaded | `756:2008` 1440×980 · `790:91` 390×900 |

### Catalog Admin — Promotion management

| Type / state (exact Figma name without viewport suffix) | Node ID and native frame size |
|---|---|
| Screen: Promotions / Destination / Loaded | `1057:1327` 1440×1280 · `1057:1328` 390×1360 |

### Content — Public Content discovery

| Type / state (exact Figma name without viewport suffix) | Node ID and native frame size |
|---|---|
| Screen: Content / Ideas Hub / Default | `864:3790` 1440×1140 · `864:3830` 390×1540 |
| State: Content / Ideas Hub / Empty | `864:3853` 720×520 · `864:3861` 390×600 |
| Screen: Content / Taxonomy result / Room or topic | `864:3868` 1440×752 · `864:3887` 390×984 |

### Content — Public reading and shopping guidance

| Type / state (exact Figma name without viewport suffix) | Node ID and native frame size |
|---|---|
| Screen: Content / Idea Article / Standard | `864:3904` 1440×1260 · `864:3929` 390×1400 |
| State: Content / Idea Article / With product references | `864:3949` 1440×1314 · `864:3986` 390×1764 |
| State: Content / Idea Article / Product reference degraded | `864:4012` 1440×964 · `864:4032` 390×1144 |
| Screen: Content / Guide / Standard | `864:4047` 1440×1064 · `864:4073` 390×1264 |

### Content — Public editorial landing

| Type / state (exact Figma name without viewport suffix) | Node ID and native frame size |
|---|---|
| Screen: Content / Editorial Landing / Standard | `864:4098` 1440×1500 · `864:4144` 390×1750 |

### Content — Admin Content inventory and curation

| Type / state (exact Figma name without viewport suffix) | Node ID and native frame size |
|---|---|
| Screen: Content Admin / Content inventory / Default | `864:4253` 1440×760 · `864:4315` 390×940 |
| State: Content Admin / Content inventory / Filtered | `864:4345` 720×560 |
| State: Content Admin / Content inventory / Empty | `864:4359` 720×560 |
| State: Content Admin / Content inventory / Search no result | `864:4368` 390×620 |
| Screen: Content Admin / Featured Content / Ordered placement | `864:4376` 1440×960 · `864:4413` 390×1100 |
| State: Content Admin / Featured Content / Published not featured | `864:4174` 720×600 · `864:4183` 390×700 |
| State: Content Admin / Content inventory / Unpublished | `876:7550` 720×560 · `876:7592` 390×620 |
| State: Content Admin / Content inventory / Archived | `876:7571` 720×560 · `876:7611` 390×620 |

### Content — Admin structured authoring

| Type / state (exact Figma name without viewport suffix) | Node ID and native frame size |
|---|---|
| Screen: Content Admin / Idea Article Editor / Draft | `864:6118` 1440×2100 · `864:6119` 390×2500 |
| Screen: Content Admin / Guide Editor / Draft | `864:6120` 1440×1720 · `864:6121` 390×1900 |
| Screen: Content Admin / Editorial Landing Editor / Draft | `864:6122` 1440×2180 · `864:6123` 390×2300 |
| State: Content Admin / Published + draft changes | `864:6124` 720×700 |
| State: Content Admin / Validation errors | `864:6125` 720×700 |
| State: Content Admin / Catalog reference picker / Product and category | `864:6126` 720×850 |
| State: Content Admin / Invalid Catalog reference warning | `864:6127` 720×750 |
| State: Content Admin / Published / No changes | `864:7077` 720×700 |
| Screen: Content Admin / Create content / Type selection | `876:7502` 720×620 · `876:7526` 390×760 |
| State: Content Admin / Remove block / Confirmation | `879:8013` 720×750 · `879:8014` 390×750 |
| State: Content Admin / Draft save failure | `882:8452` 720×600 · `882:8468` 390×700 |
| State: Content Admin / Draft save loading | `882:8516` 720×550 · `882:8529` 390×600 |

### Content — Admin preview and publication lifecycle

| Type / state (exact Figma name without viewport suffix) | Node ID and native frame size |
|---|---|
| Screen: Content Admin / Preview / Draft | `864:6713` 1440×1500 · `864:6714` 390×1800 |
| State: Content Admin / Publish now / Ready | `864:6715` 720×600 |
| State: Content Admin / Schedule publish / Form | `864:6716` 720×700 |
| State: Content Admin / Schedule unpublish / Form | `864:6717` 720×700 |
| State: Content Admin / Scheduled / Publish pending | `864:6718` 720×650 |
| State: Content Admin / Scheduled action failure | `864:6719` 720×650 |
| State: Content Admin / Archive confirmation | `864:6720` 720×650 |
| State: Content Admin / Unpublish now / Confirmation | `864:6721` 720×600 |
| State: Content Admin / Cancel schedule / Confirmation | `864:6722` 720×600 |
| State: Content Admin / Publish failure | `882:8484` 720×600 · `882:8500` 390×700 |
| State: Content Admin / Publish loading | `882:8542` 720×550 · `882:8555` 390×600 |
| State: Content Admin / Schedule conflict / Invalid action order | `882:8568` 720×700 · `882:8589` 390×760 |

### Supplemental Admin overlays (separate from 517 canonical denominator)

[coverage-admin-figma.csv](coverage-admin-figma.csv) contains 89 Catalog Admin rows (22 named Screen/State + 67 supplemental popup/other surfaces). The 64 exported overlays need their own matching composition comparison, especially measurement/warranty 761:2233 (720×820) / 803:612 (390×720), dimension/group 768:2868 (720×620) / 818:1131 (390×520), technical 789:9 (720×620) / 801:547 (390×560), generation and selected/result/limit dialogs, bulk price/status/Pack/media and results, default selector and reference forms. Exact sizes/IDs are in that ledger. Three noncanonical source exports failed and remain **SOURCE_BLOCKED**, not silently accepted: 806:818 Pack record Create/Edit mobile 390×720; 808:886 inactive Reusable records tab 390×720; 818:1147 Attribute option metadata mobile 390×720. Their absence does not change canonical 22/64 or 517 counts.

## Release/QA prerequisites and evidence discipline

- Developer/release owner must provision exact frozen 8df2b85 product build, isolate synthetic test-only browser/real HTTP API, PostgreSQL/Redis fixture and permissions, and establish current migration chain before QA. Recent additive source migrations 0714_product_measurements.sql, 0715_content_live_order.sql, 0716_content_schedule_timezone.sql require feature-specific exact runtime verification (legacy optional/ordering/unknown timezone behavior). Current developer CI #754 establishes scoped HTTP regression, not these individual migration scenarios; no migration was executed in this handoff. Do not infer dynamic SQL correctness from compile/unit tests or broad CI status alone.
- Independent QA uses original SRS + Figma and actual product UI/API only. No source, developer tests, DB/Redis, launcher internals, production, external provider or real customer data. Do not reuse old fixture identity, make real purchases/publication, force impossible prerequisites, or retry any prior denied action. Exercise permitted synthetic cases only in an authorized exact runtime; otherwise record CONDITION/FIXTURE_BLOCKED and required setup. Historical narrow owner-approved alternatives remain separately labeled; they do not authorize new mutations.
- Maintain separate statuses PASS_SCOPED / strict PASS / PARTIAL / UNTESTED / BLOCKED / FAIL for **this exact target**. Record each canonical SRS ID, observed expected/actual UI/API, frame node and viewport, fixture, actual result/SHA and limits; return failures to development. Only direct same-state comparisons support a visual verdict. No cross-version aggregation into “100%”.
