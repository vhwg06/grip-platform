# Independent black-box QA handoff — GRIP

This handoff describes QA execution and boundaries. **It is not an independent QA sign-off, and 100% SRS or Figma acceptance has not been established.**

## Strict black-box boundary

The independent QA team must only use the actual running product (browser UI and real HTTP API), expected requirements from the original SRS and Figma, and synthetic fixture credentials/scenarios supplied by the release owner. Do not read repository source, frontend or backend implementation files, developer-written test scripts, implementation coverage evidence, migration SQL, private runtime configuration, or the database. Never query PostgreSQL/Redis directly or manipulate their rows/keys. Do not reverse-engineer bundles. Discover supported product interactions through the UI and actual HTTP interface. QA writes its own assertions and automation; it must independently derive expected results from the specified product behavior.

Developer and independent QA evidence remain separate. The current three paired developer/reviewer teams perform source review and developer checks; approved, tested checkpoints are promoted onto main. A future independent QA pass against a frozen running runtime must derive its own assertions. No independent QA claim is based on developer implementation tests.

## Input bundle (specification only)

The release coordinator gives QA an isolated **specification-only** folder containing the original 75 source SRS documents and provenance (commit 924e743193d7d2b0eb4e9253d05fc4c4542243db), metadata-derived Figma frame inventory, and original design references. GRIP Website Design Page 1 is node 514:557. The owner-provided `/figma` export now contains all 517 named Screen/State identities with actual SVG paths (246 Screen, 271 State); use [the manifest](../figma/meta/manifest.json) and [export summary](../figma/SUMMARY.md) to select the exact node and viewport. The 600 SVG files also include foundation/extra surfaces; do not count them as 600 certified screens. Three extra Admin overlay exports failed (806:818, 808:886, 818:1147) and Page 2 is outside the export scope. Original native/scaled Figma rasters and reference SVG exports must be identified separately; old component rasters do not certify full-screen parity. The historical quota-limited reference-access record remains valid for that earlier QA run only. A missing reference or synthetic fixture remains **blocked / unverified**, not passed. Never use a developer implementation screenshot as the Figma target.

## Current frozen source anchor

The Wave 26 developer-verified main anchor is `8df2b85c9c50d83adae19d814e14fe5739c9fddd`; the exact source identity and developer/CI evidence are listed in [ACCEPTANCE.md](ACCEPTANCE.md). A separately provisioned actual running synthetic candidate, UI/API URL and authorized test accounts are required for independent runtime evidence. Revalidate every acceptance result against the exact runtime SHA; historical evidence cannot be silently copied to a successor. Use only the specification bundle and running product during black-box execution; the development team may consult implementation evidence separately.

## Runtime boundary

The release coordinator supplies:
- frozen release commit/build ID, local running web URL and real HTTP API base;
- test-only user/customer, admin and support credentials (ephemeral and privately communicated) and any explicitly documented synthetic fixture setup;
- runtime launcher if isolation requires one, without exposing source, implementation tests or database credentials.

Use a fresh disposable instance for each independent stress/fuzz/negative/role suite. Keep data synthetic. Do not test production, invoke real payment, send real emails, ship actual goods, or access personal records. Test only the authorized runtime target. QA should not seek access to infrastructure because an API action is missing: report the unavailable required behavior as a defect. Report build ID, browser, OS, viewport, test mode and synthetic fixture assumptions with findings. Test both mobile and desktop and every Figma state for which source targets are available. If an expected condition can only be induced by backend fault injection, obtain a release-owner-provisioned black-box fixture or record the scenario as blocked; do not bypass through DB/runtime access.

## Independent acceptance plan (not executed)

QA derives detailed cases from original SRS and Figma, not developer test assertions. Use only independent browser interactions and HTTP requests.

| Workstream | Required independent evidence |
|---|---|
| Catalog and merch | Typed option canonicalization and invalid/ambiguous selection; item/read lifecycle; dynamic dimensions; model/SKU readiness/defaults; media ownership; current vs historic pricing; stock advisory; responsive list/product states. |
| Checkout, Order, Aftersales | Real guest/account/B2B checkout, mutable promotion and quote expiry, concurrent last-slot/last-unit/coupon limits, idempotency/race/replay, receipt/history and immutable snapshots, partial returns and over-return denial, group cancellations/reschedules, failed dev sandbox tender and recovery. No real external charge. |
| Account, Engagement, B2B | Anonymous/customer/support/admin roles, cross-account and cross-business IDOR, membership and invitation state, guest transition, saved variant semantics, address and profile continuity, review ownership/moderation, private quotation/handoff. |
| Content | Unpublished editor/media privacy, preview, related and Catalog references after upstream changes, taxonomy, due schedule and revision races, archive/no destructive delete, media invalid format/oversize, headings/alt. |
| Security and resilience | Role/action denial matrix (not merely hidden buttons), CSRF same- and cross-origin, invalid/missing/expired cookies, malformed/oversized payloads, invalid IDs, request throttling, observable rollback/integrity, controlled synthetic load and bounded resource tests. Backend outage cases require preconfigured black-box fixtures, not direct infra access. |
| Visual/a11y | All 517 named Figma screens/states at original viewport sizes; keyboard/focus/escape, accessible names/roles, alerts, contrast, zoom/reflow and relevant WCAG checks. Collect actual UI screenshot/geometry diff against authorized source reference with matching fixture state and assets. Nonidentical or absent references remain open. |

Record request count, concurrency, duration, public response outcomes, throughput/errors and p50/p95/p99 where useful, with reproducible input seeds and sanitized evidence. Use bounded fuzz and load on the disposable instances; no production traffic or infrastructure probing. Distinguish external-provider gaps from test success. For every defect send SRS requirement ID and Figma node (where applicable), frozen build, fixture, steps, expected vs actual, observed browser/network evidence, severity and impacted feature. Return to the original developer; new frozen candidate after remediation. QA independently verifies the fix plus relevant regression and negative cases. Record blocked scenarios and missing visual exports separately. No 100% pass until all required scenarios and target visual comparisons are actually verified.
