# QA5 Commerce — B2B Pack handoff and explicit current terms

Developer regression **PASS** for Commerce on R9-final-bin, actual Rust/Axum + disposable PostgreSQL/Redis and Chromium 390/1440. Independent release9 QA still required. No production orders/payments and no frozen R8 source/runtime/evidence edits.

## QB-PACK remediation

- B2B cart requires current canonical `pack` and explicit `packDetails` (null for known no structured reference) from the authorized current-handoff adapter. Quote checks exact SKU, quantity, label and structural Pack reference/name/units/composition. Stale Pack must never silently substitute. Legacy ordinary storefront carts may lack details; backend quote provides authoritative metadata.
- Cart summary counts actual sellable units (e.g. **2 bộ**, not 8 base pieces). Current Pack quantity and composition display in cart, checkout, confirmation and historical Order from true data. Unknown historical Pack details are clearly unavailable; no invented composition. Same Pack labels are not duplicated as configured dimensions.
- Review shows accepted quotation total and current total, old Pack versus current Pack when the backend marks a change/legacy unknown. Explicit checkbox applies only to current quote ID, is retained when that quote is unchanged, revoked when selection/quote changes, and sends `handoff_revalidation_accepted:true` only for a confirmed current quote. Confirmed 409 keeps cart but requires re-quote; stale current Pack can recover via internal Business Solutions request/handoff path.

## Actual changed composition browser (dedicated Commerce)

`frontend/tests/commerce/handoff_pack_review_browser.py`: **PASS 2/2**, separate fresh fixture per viewport (Pack reference name unique).
- Customer had accepted an immutable quote for fixed Pack "Bộ 4 QA", Red typed exact variant, qty 2 packs, unit120k. Current cart had exact composition4.
- Staff changed actual Pack master composition 4→5 after handoff. Checkout quote correctly rejected stale cart identity; no order/payment. Return link rebuilds cart from authorized current handoff, exact current composition5; accepted quote history unchanged.
- Review shows old "1 bộ gồm 4 chiếc" versus current "1 bộ gồm 5 chiếc". Placement disabled until acknowledgement. Payment/review navigation with unchanged quote retains acknowledgement. Changing delivery date invalidates it; explicit re-confirmation required.
- Actual order placement payload sent acknowledgement true. Historical order current Pack composition5 and qty2; immutable accepted quote composition4 retained; merchandise240k, delivery80k, total320k. No JS errors/overflow.

## Direct SF06 regression

Existing `frontend/tests/commerce/fixed_pack_browser.py` **PASS 2/2** (390/1440) against final R9 bin: direct fixed Pack remains valid, qty2×120k =240k, actual quote/order/receipt canonical Pack, total320k delivery included, no B2B acknowledgement needed.

## Other verified evidence
- Integrated Svelte checker: **0 errors / 0 warnings**; full npm unit suite **47/47 PASS**.
- Backend actual changed Pack/current price/stock, denial without acknowledgement then valid placement and immutable history: `backend/tests/business_pack_acceptance.py` PASS.
- Backend genuine R8→R9 upgrade fixture: `backend/tests/business_pack_upgrade.py` legacy quote absent Pack naturally, current canonical exact, legacy_unknown acknowledgement required, historical quote unchanged; actual **HTTP** PASS. No direct historical SQL mutation by Commerce. Browser legacy-specific flow is not separately claimed here.
- Product checkpoint `0d065d8e68d1cbb046c02802ae6de97e9bc96414` on `repair/qa5-commerce`. Accountbiz and Backend own separate B2B adapter/API checkpoint evidence.
- Selected actual synthetic screenshots materialized in R9 local `docs/evidence/commerce/qa5/`; SHA-256 inventory below for integration. Full new local evidence: `commerce/repair9-pack-handoff/` and `commerce/repair9-direct-pack/`. No frozen R8 evidence modified.

## Selected screenshot SHA-256 inventory

- `direct-review-1440.png`: `cffc8ffc4e034f62462fa3aba7adaa44bb91a0ee775a94b1f49416286ebef160`
- `direct-review-390.png`: `d7c5474146af3c3e609e0aa763e8d0933d16b2b72f8bdb1c19cf82284091a3d9`
- `pack-confirmed-order-1440.png`: `be9fec31b14f53447ddb437255f4e349014b6e5125c5ae48ea7b13dbd33db670`
- `pack-drift-blocked-1440.png`: `9f5e507d75275661cc170fcdd942e2724a92b80f6787137cac2b3b68220796f0`
- `pack-drift-blocked-390.png`: `6de37b115b740b7a578ac4cbc0f29d34ebdeafc667564b9eaed1845b301a5f48`
- `pack-revalidation-1440.png`: `e2119e85a7bf9c23a142c184f8449b6f44462290b3e8fa4e21bde5720de7aaf7`
- `pack-revalidation-390.png`: `57db852f55717c6d61681820bbe21d4ccc3dfce7c85693f078ea88ea35beebeb`
