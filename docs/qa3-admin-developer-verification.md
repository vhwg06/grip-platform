# QA3 Admin developer verification — R7

**Status:** Scoped developer verification passed; independent QA R7 replay remains required. This does not establish Figma pixel parity or full SRS coverage.

- Release6 base: `acf89a0fc854db565cd49e562d9ab06cfadf5f53`.
- Admin source candidate: `b2632f88ccbbaa167071cc57f931942fc222d47e` and `9d41d85f888981fc59b9d655cb9ac90a5b04f2b8`.
- Corrected developer test fixtures: `645e312f5de9230b7a3e6dbde0810686fd78c30f`. Updated public reads to assert and use canonical name-generated slugs rather than private IDs; no existing acceptance checks removed.
- Executed on combined R7 source with synchronized Rust binaries, actual PostgreSQL and Redis, and real Chromium. Separate fresh synthetic localhost fixtures for each live regression. No production data or external purchases.

| Scoped developer check | Actual result |
|---|---|
| `backend/tests/catalog_model_semantics_live.py` | PASS — normalized omitted slug, unique suffix, persisted explicit slug on rename, `PRODUCT_SLUG_ALREADY_EXISTS`, lifecycle/delete errors, global ProductImage ownership including deduplicated legacy IDs and reference reservation, reusable asset paths, rollback, active last-sale-ready guard, locked slug, explicit discontinue and reserved archived slug. |
| `backend/tests/catalog_readiness_live.py` | PASS — structured 422 readiness blockers, unchanged private Draft, canonical public slug after publish, known consecutive gallery/SKU revision and external stale refusal. |
| `backend/tests/catalog_dimensions_acceptance.py` | PASS — canonical dimensions, exact units, stable variant identity, partial generation/retry, limit boundaries, public compatible options, default readiness, media and technical behavior. |
| `frontend/tests/admin-live-browser.sh` | PASS — real staff workflow, typed product/gallery/publish, authenticated roles and invalidation, real support case reporting and staff lookup by human order code, **part and quality cases with identical order line, quantity and description distinctly represented in list and detail**, responsive width/no page exceptions in exercised browser context. |
| `node --test frontend/tests/admin.test.mjs` | 6/6 PASS. |
| Svelte/TypeScript check | 0 errors, 0 warnings. |

The original independent QA evidence remains unchanged. The old readiness and dimensions test fixtures initially returned 404 after the corrected omitted-slug behavior; their public route assertions now use the returned canonical slug and verify it is distinct from the internal ProductModel identity, so draft exclusion checks are meaningful.
