# Administrative workspace

The admin surface is in `frontend/src/features/admin`. It uses the existing Svelte 5/TypeScript shell and foundation controls, not a second application. In live mode, the operator signs in using a persistent staff email/password or explicitly configured bootstrap token; the frontend retains no token in local storage and uses the HTTP-only staff cookie. Demonstration mode is explicitly marked and uses local fixtures only.

## Running verification
- `frontend/tests/admin.test.mjs` exercises the mock domain, lifecycle, uniqueness, canonical generation and promotion validation.
- `frontend/tests/admin-browser.cjs` exercises actual rendered mock workflow on desktop and mobile. Product captures are in `docs/evidence/admin`.
- `backend/tests/catalog_refs_live.py` exercises real guarded hierarchy, typed reference and product assignment APIs.
- `backend/tests/catalog_dimensions_acceptance.py` exercises the typed model, generation, technical data, gallery, preview, canonical/normalization and lifecycle gates.
- `backend/tests/promotions_live.py` exercises authenticated HTTP staff configuration, scoped pricing, per-line coupon allocation, free shipping, stale quote rollback, exactly one successful concurrent final redemption, and unchanged purchase-time evidence.
- `frontend/tests/admin-live-browser.sh` (launched from a disposable backend test fixture with `ADMIN_TOKEN`, the localhost endpoint and Playwright available) covers staff sign-in, create typed reference, draft product, dimension, preview/generate variant, pricing + stock + default, media gallery, private storefront preview, publish, public projection Pack assignment, staff provisioning, last-active-admin protection, support sign-in, session revocation on role change, and mobile width.

Never use these integration tests against production; they create synthetic products and purchase fixtures.

## Functional boundaries

A new draft can opt in to typed dimensions. Existing records with already assigned legacy SKUs are deliberately not coerced into a new tuple or assigned fabricated master IDs. Their separate editor remains available. Shared references have immutable identities after use, explicit activation and reference-safe deactivation. Product publication requires an explicit sellable default and primary media. Typed variant identity is stable; new generated variants are inactive until configured. Bulk actions return independent results, do not rewrite variant identity or previous orders, and do not represent stock or Pack quantity as purchase quantity.

Promotion pricing is server-authoritative; only order placement consumes coupon usage in the same transactional write. Catalog cards evaluate independent quantity-one product prices. Checkout recalculates using actual selected delivery fee; historical checkout commercial evidence is not updated by later promotion edits.

Admin operations include order detail, fulfillment groups and split/transition history, returns and support case progression, B2B consultation/proposal/quotation, review moderation, customer directory and profile, and membership business evidence. Staff role management uses persistent server-authorized principals with audited create/edit, role and activation changes, last-active-admin guard and session invalidation. Staff reschedule uses the same slot/version/capacity guards as customer reschedule. Bulk Pack assignment supports non-Pack-dimensional typed variants, refusing any change to a canonical Pack dimension. Some specialized evidence/action dialogs and exact per-state visual composition remain open. No actual refunds or unapproved integrations are fabricated. The combination of local or live tests is not an official full BDD pass.

## Figma and SRS evidence

`coverage-admin-figma.csv` maps each administrative frame/state/pop-up from the authorized Figma metadata. Not every state has an independently verified implementation. `coverage-admin-srs.csv` maps business requirement IDs, scenario IDs and implementation/evidence. Actual source Gherkin files from the authorized project can be found in `docs/reference-tests/catalog`. Passing unit/API/browser tests verify their specific executed behaviors; they don't establish pixel parity or official acceptance per source scenario.

The design connector returned metadata but refused further high-fidelity frame contexts at its quota. The admin layouts therefore use source metadata, requirement text, foundation primitives and accessible forms; none of the original admin frames is claimed visually matched. The screenshots are implemented output only, not diff references. Obtain approved Figma frame exports/context, render each route/state at the indicated viewport and compare all spacing, typography, colors, assets and responsive behavior before marking visual acceptance complete.
