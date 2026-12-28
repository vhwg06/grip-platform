# R28 visual coverage coordination checkpoint (not acceptance)

Target frozen candidate: `f8839b009fd94f0267ac92c71c1580db3a46c447`. User-provided canonical source pin: `3dced1bfc7fa3dbd99e01985a6f1a4cc9b6d1d71`. All 517 canonical frame identities were previously verified against the direct source manifest; this work used existing local reference metadata and already committed independent QA records through R27. No new Figma calls, image/asset transfers, rendering, app source inspection, product actions or QA product tests were performed. **Every row is unadjudicated on R28 in this coordination checkpoint.** Do not inherit historical pass or compute a global pixel score.

Join `frame-ledger.csv` to the canonical existing 517-frame inventory by node_id for original names and states. Node-level evidence is a conservative reviewed subset, not a claim of exhaustion: exact IDs in structured actual screenshot metadata and explicit actual-comparison report rows, not inference from similar screens, dimensions or module-level pass. Evidence IDs resolve to pinned private QA commit/path in `evidence-index.json`; release number is the QA evidence publication context, NOT proof of the exact capture candidate (older captures can be retained in later reports). A later QA branch mentioning an earlier capture is not a rerun. Re-check exact capture candidate and fixture in linked report before using evidence. No screenshot bytes, user-source raw SVGs, private data or private local file paths are included. Unmatched records need lookup rather than assumption; local historical screenshots not corroborated by reviewed committed node-level evidence are intentionally not counted.

## Historical distribution (counts, not percentages)
- OBS: 192, explicit historical node-level actual capture or structural comparison, scoped only; fixture/copy/layout drift may remain.
- FIXTURE: 8, explicit analogue or shell-only fixture limitation.
- BLOCKED: 7, historical not established, no matching actual reviewed. A later actual run may exist; do not infer current block.
- NO_MATCH: 310, no exact committed actual match found in reviewed records; not proof never tested.

| Module | Total | OBS | FIXTURE | BLOCKED | NO_MATCH |
|---|---:|---:|---:|---:|---:|
| Catalog Admin | 22 | 21 | 1 | 0 | 0 |
| Account | 92 | 8 | 3 | 0 | 81 |
| Content | 64 | 57 | 2 | 5 | 0 |
| Catalog Public | 42 | 10 | 0 | 0 | 32 |
| Checkout | 54 | 30 | 0 | 0 | 24 |
| Order | 78 | 8 | 0 | 0 | 70 |
| Aftersales | 50 | 10 | 0 | 0 | 40 |
| Engagement | 79 | 16 | 0 | 0 | 63 |
| Business Solutions | 28 | 24 | 2 | 2 | 0 |
| Unsectioned | 8 | 8 | 0 | 0 | 0 |

## Reference availability (separate from actual-product evidence)
D131 = 131 existing direct original SVG + native static raster derivative pairs, existence rechecked; 103 observed/fixture-limited; 28 lacking historical actual match here.
D14 = 14 additional previously materialized, verification-manifest-backed direct source/raster pairs, existence rechecked; 10 observed/fixture-limited, 4 no match.
DERIVED = 356 remaining locally available label+geometry-corroborated composite native crops; structural guidance only, renderer can fragment glyphs and photos. 87 historical observed/fixture-limited, 269 no actual match or not established.
NOT_LOCAL = 16 direct canonical repo identities, no local source reference materialized; do not retrieve as part of this task. Counts are exclusive; the 14 extras override eight earlier derived and six earlier unmatched identities. Direct derivatives also are not guaranteed Figma screenshot pixel equivalents.

## Priority queue
P1 direct existing fixture only = inspect actual already-owned synthetic order/case, eligible return/support form, existing status or readback without new order/case or actual mutation. This queue is conditional, not a promise of a fixture.
P2 current retake existing direct = current actual safe comparison using same pathway only.
P2 derived safe read/unsubmitted form = public browse filter/keyboard affordances; Account overview/profile/address/security and staff directories; Track Order lookup/safe failure; blank invalid Checkout buyer/empty admin orders; Saved lists empty, create dialog, private share settings; no-published-review view. Explicitly do not create an order/review/publication. Use available synthetic fixtures; geometry not pixel parity.
P3 state/fixture dependent, derived retake or controlled failure only = no forced state, no unapproved mutation. Existing known fixture or explicitly permitted normal isolated fixture prerequisite, then independent QA. P4 source not local = source availability remains blocked by transfer limit, no retry/bypass.

## Already local direct with no reviewed historical match or blocked
- 968:5291 (720×760): Order action / Stale failure / Desktop 720 — P3_EXISTING_FIXTURE_OR_AUTHORIZED_CONTROLLED_FAILURE_ONLY
- 968:5292 (390×760): Order action / Stale failure / Mobile 390 — P3_EXISTING_FIXTURE_OR_AUTHORIZED_CONTROLLED_FAILURE_ONLY
- 968:5938 (720×900): Reschedule fulfillment / Result / Admin Desktop 720 — P3_EXISTING_FIXTURE_OR_AUTHORIZED_CONTROLLED_FAILURE_ONLY
- 968:5939 (390×800): Reschedule fulfillment / Result / Admin Mobile 390 — P3_EXISTING_FIXTURE_OR_AUTHORIZED_CONTROLLED_FAILURE_ONLY
- 978:7405 (720×980): Return item / Prepared request and next step / Desktop 720 — P3_EXISTING_FIXTURE_OR_AUTHORIZED_CONTROLLED_FAILURE_ONLY
- 978:7406 (390×1160): Return item / Prepared request and next step / Mobile 390 — P3_EXISTING_FIXTURE_OR_AUTHORIZED_CONTROLLED_FAILURE_ONLY
- 978:7789 (720×700): Existing case / Backend-safe status / Desktop 720 — P1_DIRECT_EXISTING_FIXTURE_ONLY
- 978:7790 (390×730): Existing case / Backend-safe status / Mobile 390 — P1_DIRECT_EXISTING_FIXTURE_ONLY
- 978:7403 (720×680): Return item / Select eligible item and quantity / Desktop 720 — P1_DIRECT_EXISTING_FIXTURE_ONLY
- 978:7404 (390×740): Return item / Select eligible item and quantity / Mobile 390 — P1_DIRECT_EXISTING_FIXTURE_ONLY
- 993:9043 (720×1080): Missing order item / No active delivery / Customer Service route / Desktop 720 — P1_DIRECT_EXISTING_FIXTURE_ONLY
- 993:9081 (390×1180): Missing order item / No active delivery / Customer Service route / Mobile 390 — P1_DIRECT_EXISTING_FIXTURE_ONLY
- 978:7629 (720×920): Missing product part / Support route without parts contract / Desktop 720 — P1_DIRECT_EXISTING_FIXTURE_ONLY
- 978:7630 (390×1050): Missing product part / Support route without parts contract / Mobile 390 — P1_DIRECT_EXISTING_FIXTURE_ONLY
- 978:7677 (720×820): Quality problem / Evidence not required / Desktop 720 — P1_DIRECT_EXISTING_FIXTURE_ONLY
- 978:7678 (390×820): Quality problem / Evidence not required / Mobile 390 — P1_DIRECT_EXISTING_FIXTURE_ONLY
- 978:7679 (720×1020): Warranty help / Coverage review / Desktop 720 — P1_DIRECT_EXISTING_FIXTURE_ONLY
- 978:7680 (390×1160): Warranty help / Coverage review / Mobile 390 — P1_DIRECT_EXISTING_FIXTURE_ONLY
- 987:8528 (720×1060): Return item / Stale eligibility / Desktop 720 — P3_EXISTING_FIXTURE_OR_AUTHORIZED_CONTROLLED_FAILURE_ONLY
- 987:8572 (390×1160): Return item / Stale eligibility / Mobile 390 — P3_EXISTING_FIXTURE_OR_AUTHORIZED_CONTROLLED_FAILURE_ONLY
- 987:8698 (720×1060): Return item / Submission failure / Desktop 720 — P3_EXISTING_FIXTURE_OR_AUTHORIZED_CONTROLLED_FAILURE_ONLY
- 987:8742 (390×1160): Return item / Submission failure / Mobile 390 — P3_EXISTING_FIXTURE_OR_AUTHORIZED_CONTROLLED_FAILURE_ONLY
- 995:9170 (720×1060): Return item / Reason required / Desktop 720 — P1_DIRECT_EXISTING_FIXTURE_ONLY
- 995:9214 (390×1160): Return item / Reason required / Mobile 390 — P1_DIRECT_EXISTING_FIXTURE_ONLY
- 987:8783 (720×1040): Damaged item / Stale support eligibility / Desktop 720 — P3_EXISTING_FIXTURE_OR_AUTHORIZED_CONTROLLED_FAILURE_ONLY
- 987:8821 (390×1180): Damaged item / Stale support eligibility / Mobile 390 — P3_EXISTING_FIXTURE_OR_AUTHORIZED_CONTROLLED_FAILURE_ONLY
- 987:8929 (720×1040): Damaged item / Support submission failure / Desktop 720 — P1_DIRECT_EXISTING_FIXTURE_ONLY
- 987:8967 (390×1180): Damaged item / Support submission failure / Mobile 390 — P1_DIRECT_EXISTING_FIXTURE_ONLY
- 978:7791 (720×760): Existing case / Load failure with reference preserved / Desktop 720 — P1_DIRECT_EXISTING_FIXTURE_ONLY
- 978:7792 (390×940): Existing case / Load failure with reference preserved / Mobile 390 — P1_DIRECT_EXISTING_FIXTURE_ONLY
- 1126:1586 (1440×1320): Business Solutions Admin / Proposal builder / Catalog selection unavailable or unpublished / Desktop 1440 — P3_FIXTURE_BLOCKED
- 1126:1633 (390×1540): Business Solutions Admin / Proposal builder / Catalog selection unavailable or unpublished / Mobile 390 — P3_FIXTURE_BLOCKED

This queue is an audit aid only. The 517 target frame visual gate remains open. Earlier release reports, scoped SRS success and source-map completeness are not product acceptance.
