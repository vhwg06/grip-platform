# Content acceptance and limits

Functional evidence, not pixel acceptance.

- Fresh PostgreSQL 17 + Redis + Axum: `backend/tests/content_acceptance.py` passed staff/guest isolation, separately managed taxonomy and rejected unknown/duplicate labels, 4 MiB bounded media route with real synthetic PNG over the global 256 KiB body cap, wrong MIME rejection and private media gating, stable unique slug and optimistic version, typed product/related references, publication projection and rank, draft revisions, schedule/cancel/expiry, archive and immutable retention.
- Fresh services + Vite + real Chromium: `frontend/tests/live-content.py` passed staff denial then test session, taxonomy creation and assignment, editor block/media upload and saved private preview, separate anonymous 390px visitor, publish projection, uploaded image visibility, featured inventory rank exposed in public hub, archive removes both article and photo. Staff viewport 1440px.
- `frontend/tests/content-domain.test.mjs` covers pure draft/public and scheduling transitions, invalid accessibility/product/taxonomy, deactivation and rank safety.
- `frontend/tests/smoke-content.py` covers responsive shell, keyboard escape, discovery filtering, guide detail, draft privacy, preview, published revision isolation and unpublish in fixture mode.
- Content CMS and media are live-only when configured; fixture editorial copy is original synthetic demonstration, not a transcription of Figma.

Remaining issues include exact Figma source copy/assets and all 64 frame/state comparisons (quota block); client-rendered SEO/indexability; dedicated network/timezone/accessibility variants for every screen; complete end-to-end Content-specific product price/Save and degraded-related behavior checks; full image decode/resource-hardening (only size, declared MIME and signature are validated); additional product-defined curation placements and further taxonomy management if needed. See the individual SRS and Figma ledgers.
