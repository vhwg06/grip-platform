# GRIP release8 independent storefront QA
Freeze commit c77dfa8019f375379ccb747024e72a135740a651; tree caabac7e3790442d0ba5cda558d1a6a2f7bc450a. Actual frozen isolated running product, Chromium 390×844 / 1440×900 CSS viewports, real browser and HTTP only. No implementation/source/dev test/database/cache/launcher internals accessed. No actual orders or real payments. Original SRS and canonical BDD only plus independent previous QA evidence.

## Verdict
All assigned release8 storefront regression gates passed. No confirmed new product defect in this scoped round; no universal SRS/Figma certification. Model-001/004 current direct supplement owned by Admin; no duplicate claim. Other lanes own checkout review/business/admin/payments. 
- SF06: 18/18 corrected fixture/checkout-start/PDP/cart/refresh assertions. 
- Exact Catalog BDD: 12/12 SC-GREEN-PUBLIC-001–008 / SC-GREEN-PREVIEW-001–004. 
- Consolidated actual BDD + SF02/03 + G17/G19 + detached error/discard/retry + saved direct add: 43 PASS, 0 FAIL.
- SF04 normal navigation 12/12 carts accurate, 12/12 checkout no duplicate; 5 early pre-navigation successes produced a raw destination-only FAIL (timing qualifier). Under explicit browser network delay, genuine detached logo/content/account both widths fully settled UI 18/18 PASS. 
- G06 contextual guest Save + correct category SF01: 6 PASS with two blocked raw saved-detail locator alias probes; direct saved add and membership independently checked in combined matrix. Raw timing/selector observations remain retained, distinct from product defects.

## SF06 — FIXED
Actual staff-created products:
1. fixed master Pack `Bộ 4 QA` (sale unit bộ, 4 pieces), ProductModel fixed MasterReference, only Finish Red dimension; SKU qa-r8-fixed-red, slug qa-r8-fixed, price120000 VND, stocked8, active explicit default. Public detail pack derived into variant.pack as expected.
2. actual Pack Dimension `Bộ 4 QA Dimension` with separate Finish Red, SKU qa-r8-dim-red, slug qa-r8-dimension, same price/stock/default.
Guest opens each PDP at both widths. Selected exact SKU, Quantity2, PDP helper `2 bộ × [correct pack]`. Actual Cart editable line Red + exactly one pack helper `2 bộ × Bộ 4 QA` / `2 bộ × Bộ 4 QA Dimension`, quantity2, 240,000 VND. Both reload and checkout first-step order summary show same pack and amount. Desktop separately shows one identical summary label and one editable line label, expected. The initial whole-body count assertion returned two raw FAILs; corrected line-scope checks found no duplicate within either line. No regression of dimension Pack behavior. Cart qty exact, no Pack interpreted as 8 quantity units. Checkout final review/accepted history covered by commerce lane; this report independently covers first checkout summary, not placement.
Raw and normalized pack matrices plus fixed-public.json / dimension-public.json and independent scripts durable.

## Canonical exact BDD
Independent synthetic fixture: enum QA Color Blue/Green/Red, numeric QA Size canonical200/300mm, QA Technical typed 25→26cm, QA Fixed text; draft grip-handle-a, two legitimate media with distinct primary ownership. Red/200 active explicit Default price180000, Blue/300 active cheaper100000, Green inactive zero. Separate published exact Red/M 120000, Green/M inactive priced90000, Red/L non-sale-ready zero, dedicated QA Handles category. Then discontinue second product and create fresh Draft. 
- PREVIEW-001 PASS private Draft preview projection/readiness and no public listing/detail.
- PREVIEW-002 PASS ordered content, gallery, fixed, dimensions/options, excludes operational state.
- PREVIEW-003 PASS expensive explicit Default price, selection, SKU, media priority.
- PREVIEW-004 PASS typed technical 250→260mm canonical while variant ID/dimension identity unchanged.
- PUBLIC-001 PASS active list excludes draft/discontinued, only unique ProductModels with sale-ready variants; real GET statuses 200/404/404.
- PUBLIC-002 PASS stable exact slug detail, ordered projection, selling price/typed technical/no operational data, missing lifecycle projections.
- PUBLIC-003 PASS actual shopper default Red/200 selected, SKU and 180000, assigned variant media.
- PUBLIC-004 PASS exact Red/M resolve; missing/partial/extra/inactive/non-sale-ready variant null.
- PUBLIC-005 PASS equivalent 20cm→same canonical 200mm variant.
- PUBLIC-006 PASS compatible options order, excludes inactive and incompatible options.
- PUBLIC-007 PASS fallback model media vs explicit Red own primary.
- PUBLIC-008 PASS actual categories and limit1 filter.
Actual BDD assertions in bdd-cases.json and final-combined-cases.json; saved real projections draft-preview.json/public-detail.json/red-m-public.json.

## SF01–04, G06 and accessibility
SF01 category helper both widths meaningfully varies bench versus sofa. SF02/SF03 real inventory drops8→0 through separate staff UI, stale shopper qty2 retained, now Hết hàng no ordinary Add, fresh disabled stepper both widths.
SF04 normal 12 Add→real logo/content/account/cart link interactions, correct MOC-DARK qty2/6,380,000 VND every cart, no checkout duplicate. Five raw destination-only failures were not actually detached: observed aria-live polite PDP success before route settled, documented MutationObserver rendered accessibility DOM history. To ensure true detach, Chromium browser network latency650ms (actual local HTTP, no response fake, no implementation access) then click Add→real destination link immediately. All six actual logo/content/account routes both widths observed one visible role=status `Đã thêm vào giỏ hàng. Ghế băng Mộc · Gỗ tối · Số lượng 2` incl dismiss and View cart. First throttled run's six Cart assertions read `Đang tải…` at 400ms; corrected suite explicitly waits actual rendered Gỗ tối cart line and actual checkout heading; all 18/18 pass and no duplicate notice. Cart exact qty2 and total. 
Additional local transport one-shot abort of actual Resolve request (not forged response), real navigation logo; four fresh contexts (retry/discard each width) see role=alert exact Gỗ tối qty2, no success, Cart unconfirmed request explicitly excluded, Retry produces one exact line qty2 total6,380,000 and Discard empty cart. 12/12 combined assertions pass. 
G06 actual guest Save dark qty2 → contextual auth → same PDP with MOC-DARK qty2 and Đã lưu; one saved exact Dark line each width. Raw manual revisit probe locator not matched because action is `Xem chi tiết và lựa chọn`, no defect asserted. Earlier R7 manual revisit uses product default, not explicit canonical requirement. R8 additional direct Add from saved exact dark1/3,190,000 and list membership stays one, both widths. Admin/Account owns checkout auth.

## G17/G19 content
Normal actual authoring, article product card links to exact canonical product PDP, price updated from180000→225000 without editorial republish, discontinues product -> article unaffected and product card gone with public detail404. Further single fixed Pack SKU article initially 120000 stock8; authoritative staff updates155000 & stock0; fresh article now155000, Tạm hết hàng, no Add. Restock8 returns live Add without republish. 
Related Article B linked from A; featured B1/A2 -> B first, unfeature -> A hero and B still discoverable, unpublish B -> no related link and no public hub item, archive B -> still listed archived via admin. G17 and G19 full assigned checks passed.

## Durable evidence
Private branch qa/release8-storefront, path qa-evidence/release8/storefront: pack-actions/pack-run, pack raw+corrected matrices, public projections, bdd-actions and BDD current matrix/projections, secondary.py, recovery-actions.py, pending.py and normal/raw delay and corrected settled latency matrices, g06 and saved-add scripts/results. Screenshots from actual public pages in /workspace/shared/grip-qa-results/storefront-r5 if authorized coordinator archives. No credentials or real private data in listed evidence. 41 missing Catalog Public frame raster references and remaining states not covered cannot be certified; independent visual lane owns available originals. Findings are exact scoped independent checks, not implementation coverage or 100% product acceptance.