# R13 local restoration, 2026-12-28 (VN)

Frozen candidate unchanged: 62817142841b09a52be9623484fde964145579b5, tree 1a89cd9472d0e8376080d67a1ae7baf972cd98d7. The cloud VM reset after earlier QA; minimal required exact runtime inputs were restored using private Git blob SHA-1/mode checks, not a production deployment. R13 standalone build provenance remains on validation/release13-build.

- Rust 1.101.0: locked all-targets test 23 passed, locked binary build succeeded (one preexisting unused-function warning).
- Frontend locked npm ci, Svelte check 0 errors/0 warnings, live production bundle successful, 35 files. Packaged aggregate SHA256 **0af0766ffbd40a08fcb2295cada09150acbd247a14699cc9df499bfabb234a10** exactly matches pre-reset artifact.
- Newly compiled binary SHA256: grip-api b1a874e02c8c69671e649cb339bf025c0804c2df1d804579ad3670a85d343731; grip-provision 6b3ad306d8c3d7fb3b55d37e0ca7d029d3e45cad42ff0fa26d04db6562fa39ab. These are restored build bytes, not the old binary identity.
- PostgreSQL17.12, Redis8.0.2 and Chromium158.0.8127.0 installed isolated to disposable VM.
- Actual local static Chromium smoke both 390/1440 passed. Existing synthetic members fixture seeded by local HTTP, named staff login and localized role/status UI verified. Child process had no DB, Redis or bootstrap credentials.
- No application source modifications, production orders, payments, external shipments, email, public publishing, GitHub main updates or new hosted workflow runs. Independent QA remains separate and limited to the approved synthetic cases; no full SRS/Figma acceptance claimed.
