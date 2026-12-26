# QA4 Commerce repair — release8 candidate

Developer regression PASS against actual R8 Rust/Axum, PostgreSQL 17, Redis, and Chromium 390px/1440px using disposable synthetic fixtures. Independent release8 QA still required. No frozen R7 source/runtime/evidence edits.

## G09-SPLIT-01 — historical allocation identity
A fulfillment group now renders product name, purchased variant label, SKU and exact allocated quantity from the immutable Order item referenced by allocation line_id. It never substitutes the current catalog or another variant; missing mappings explicitly say unavailable. Other group/date/status/history/action logic remains unchanged.

Actual browser fixture used normal checkout/placement and staff split, reschedule, confirm, transit APIs. Two groups Natural1/Dark1, Dec28/Dec29 and in transit/preparing, displayed distinct MOC-NATURAL and MOC-DARK exact historical labels at both widths. Only eligible preparing group offered reschedule; no Cancel action after group started transit. No JS errors/overflow. Script `frontend/tests/commerce/split_labels_browser.py` PASS 2/2.

## SF06 — fixed Pack MasterReference
Producer already carries actual `variant.pack` separately from variant label. Cart, buyer/payment/review summaries (including compact mobile), confirmation and historical Order render the canonical pack label with sellable quantity, e.g. **2 bộ × Bộ 4 QA**, without multiplying quantity by the underlying 4 units or duplicating a Pack dimension in the label. Quote projection now includes canonical purchased name, variant label and pack alongside exact SKU/qty/unit price; checkout rejects silent pack/qty identity drift and the existing placement transaction revalidates full quote snapshot.

Actual staff fixture created Pack master "Bộ 4 QA" (4 base pieces), fixed MasterReference independent of only Finish dimension Red, published an active variant at 120,000 VND/unit. For both 390 and 1440, actual PDP/Cart shows 2 packs, Cart and authoritative quote merchandise 240,000, delivery 80,000, actual total 320,000. Buyer, Payment, Review, success receipt and Order details preserve exact pack, SKU and quantity; historical order items and quote snapshot returned pack and qty2. Canonical generated SKU is normalized lowercase and test uses public DTO identity. No real payment. Script `frontend/tests/commerce/fixed_pack_browser.py` PASS 2/2.

## Evidence and regression gates
- Actual developer browser 4/4 cases (G09 2/2, SF06 2/2); separate storefront producer regression fixed vs dimensional Pack passed 4/4.
- Integrated Svelte checker 0 errors/0 warnings; npm tests 40/40; production build PASS.
- Rust test suite 22/22 and synchronized R8 quote route probe PASS (backend worker).
- Selected synthetic screenshots materialized in the QA4 candidate local `docs/evidence/commerce/qa4/` (hash inventory below; integration may attach PNG blobs); all eight actual local screenshots in new QA directories `commerce/repair8-split`, `commerce/repair8-pack`.
- Reproduce tests in disposable local harness with an isolated fresh Postgres/Redis database and synthetic ADMIN_TOKEN environment. Do not run against production.

## Selected screenshot SHA-256 inventory

- `pack-cart-390.png`: `39872562a2121b0beda934c348d32d60317a06e12491b34a7753cf979d4071c5`
- `pack-order-1440.png`: `d50915038dbabd5b382fd175f1199280cce2116fccb2343cc178d1fe030a23ca`
- `pack-review-1440.png`: `7e6085efa66da4a9b3ea65fb86fd1fd60b738ba259aba1d7f054927fda3d5887`
- `pack-review-390.png`: `d57610fb4e19c1f461cd9f5026883d1f836b355066979efa917cbe430a5d4354`
- `split-labels-1440.png`: `522dcfa0018908a8e3889f5d72bc753c9a445ed489c0fdec094595f2a7fc4d85`
- `split-labels-390.png`: `1dc27535bb5a7805ace597d3f92229468e4a940344d33d616891d8153eb801f1`
