# R11 MODEL004 developer verification

Frozen R10 base `93c9d53cd81ba9113e43922ea4b4cefa4a54a074`; backend checkpoint `dc94518c1f6f3f5d8f4c9220d6344a125deb22fc`.

Canonical spec: private `vhwg06/grip-store` commit `924e743193d7d2b0eb4e9253d05fc4c4542243db`, `test/modules/catalog/product-model/behavior.feature` blob `4af59125ed964a0856b6455053806924f22d3e15` MODEL004 requires typed description, fixed values, fixed Pack, measurements and warranty summary. SRS catalog §§6,8,21 identify optional warranty summary as ProductModel content; §22 excludes operational/warranty-claim state.

## Repair

- Optional ProductModel `warranty_summary` nullable text (max 2000 chars, normalized outer whitespace), authoritative same ProductModel CAS and lifecycle command. Existing omitted input preserves value; explicit null or blank clears. Migration 0711 adds nullable field, retains all existing Pack/readiness/identity projections.
- Staff workspace native labeled textarea with optional-content guidance; readback, normal save/publish and authenticated Draft preview; public shopper PDP presents the authored content in a native expandable section only when present. Existing aftersales link remains separate.
- Public detail and preview expose only authored summary text, not claims, inventory, warehouse, order, or purchase-limit state. Stock-only changes do not rewrite content. No Figma visual-equivalence assertion.

## Actual isolated R11 verification

Built Rust with copied dependencies; 23 tests passed. Actual fresh local PostgreSQL/Redis/API test `backend/tests/catalog_warranty_acceptance.py` exited 0:
```
PASS MODEL004 optional typed authored warranty summary, description/fixed values/Pack/measurement, private preview, public update, stock-only invariance, validation/CAS/clear/private guard, no operational fields
```
Svelte-check 0 errors / 0 warnings. Actual live Vite + Chromium `frontend/tests/admin-warranty-browser.cjs` exited 0:
```
PASS MODEL004 staff native save/reload/preview/publish/edit/clear, anonymous PDP warranty at 390/1440, stock-only preserves content and support link
```
Public PDP content and native readback verified at 390/1440, no horizontal overflow or browser errors. No frozen R10 source/runtime or QA evidence mutated. Independent QA remains required.
