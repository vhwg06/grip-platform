# R35 recovery checkpoint · 2026-12-29 07:43 UTC

**ENVIRONMENT PARTIALLY RESTORED, APPLICATION NOT READY.** This is a developer recovery report, not independent product QA, any claim of SRS or Figma parity, or a release promotion.

The exact accepted source to recover is commit `33e888e8049f4cdae6386c75ac2c6025c84be3bc`, Git tree `8ea7362ffc1a847d243a3dc6b84b881a94bf7acc` (654 tracked files). The connected GitHub service verified the pinned object and integration note. Main and its original Figma exports remain untouched.

## Checked on the replacement VM

- Frozen launcher, runtime, spec and BDD directories were absent. The VM has no authenticated private Git CLI checkout. There are no published Releases or Actions artifacts for the repository, and an R35 runtime was not found in saved files.
- Installed official Rust 1.101.0 (`4fe83d837`); signed Debian snapshot packages report PostgreSQL 17.12 and Redis 8.0.2. Both were verified with real, password-protected loopback connections to isolated, temporary databases: PostgreSQL `SELECT 1` returned `1`; Redis `PING` returned `PONG`. Services were stopped. Standalone Chromium package reports 156.0.8078.159, **not** the old Chromium 158.
- Standalone toolchain validation is not application validation. The connector-to-terminal pinned app transfer was not accepted; zero files were restored in that operation and it was not retried in pieces. Source ZIP at the exact commit, or an authorized private/local checkout, is required to proceed. No Figma or product record transfer, order, review, payment, case or outbound action.
- Once source is supplied, verify each retained blob path, mode and SHA against this exact tree; install locked dependencies; build and run developer/unit/production checks; record new artifact digests and explain differences from the historical manifests. Only then perform standalone opaque launcher smoke before inviting independent QA. The old build/spec manifest alone does not qualify current readiness.

## Aftersales follow-up: implementation review only

R35 `frontend/src/features/commerce/Aftersales.svelte` eagerly uses `api.list()` when no order ID is in the route. `backend/src/orders.rs::mine` loads the whole signed-in owner's order list; the existing Aftersales hub itself displays return/support case rows, not orders. Case detail needs the single owner order referenced by the resolved case. Creation already uses exact order detail/fulfillment. Aftersales SRS AFS-RET-003 reserves final eligibility for the backend; the SRS prefers the canonical order detail for return entry.

Proposed separate dev change **not implemented or tested here**: skip order fetching entirely for the hub, and fetch only the referenced owner-scoped order for actual existing case detail. Do not truncate order history or case lists, alter eligibility, change canonical order navigation, or fabricate cases. Verify real hub, canonical history/detail, empty/absent case, available historical case, route/reload and item context on a pinned build; mark populated fixtures untested where absent. No change to public API, application sources, main or CI was made.
