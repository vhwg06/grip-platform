# G18 scheduled-publication diagnostic — release6

Developer reproduction only, not independent QA sign-off. No product code change.

- Frozen product under test: acf89a0fc854db565cd49e562d9ab06cfadf5f53; exact fallback source and runtime rebuilt after cloud reset, 299 tracked runtime/spec blobs verified. Actual loopback disposable PostgreSQL 17 + Redis + Axum + live built UI + Chromium; synthetic staff/anonymous fixtures.
- Diagnostic: frontend/tests/content-schedule-g18.py at a30c67b5def12849f6a005db11ca34e6c672ce39. Explicit Asia/Bangkok browser zone (offset −420). Real clock; no simulated time or direct database inspection.
- Complete raw diagnostic: report.json (87,173 bytes, SHA-256 64397a5c1bde949d921e19631c2df0e197e2af8dfc165de9a04ea5ac69ba7585). Only synthetic content IDs, state, HTTP results, timestamp and request counts; no credentials.

## Confirmed observations

UI scheduled publish-only document, paired publish/remove document (heading + synthetic image), and a third scheduled draft then canceled. Server accepted UTC timestamp 2026-12-26 11:59:00Z (18:59 Bangkok) and paired removal 12:00:00Z (19:00 Bangkok), verified in actual browser PUT payload and response. Cancellation cleared both scheduled times, revision 3, draft.

| Samples | Staff state | HTTP public list/detail | Explicitly reloaded anonymous UI |
|---|---|---|---|
| 18 before 18:59+07 | All draft | All hidden; detail 404 | All absent |
| 9 during 18:59:03 through 18:59:57+07 | Publish-only + paired published; canceled draft | Both active listed, detail 200; canceled 404 | Both active visible; canceled absent |
| 3 after 19:00:03+07 | Publish-only published, paired unpublished, canceled draft | Publish-only listed/200; paired and canceled 404 | Publish-only visible; paired/canceled absent |

Actual browser detail routes confirmed at 18:59:06–07: publish-only and paired title present, paired image present, canceled unavailable. After window paired and canceled detail unavailable, publish-only detail visible. All 30 samples independently checked against expected staff status, list, detail, visible fresh UI and no schedule errors.

## Preliminary QA miss explained

The original QA script repeated Playwright `goto` to the exact same `/#/content` URL. A separate persistent anonymous browser replays that action each sample and reproduces the missing title, **without a new GET** (one original /content GET across all 30 samples). A second anonymous page uses explicit `reload()`: 31 total /content GETs, matching direct fresh HTTP results and lifecycle throughout; server response carries Cache-Control: no-store. Thus the original same-document traversal was not a fresh listing observation. Timezone, backend scheduling, eligibility, fresh listing/detail, cancellation and removal behavior did not reproduce the preliminary P1.

CNT-PUB-004/005/006/007 and AS-06/07/08 concern eligible exposure after successful scheduled publication, removal and cancellation. Reviewed Content SRS §§20–28 and UI/UX/reconciliation docs; no explicit auto-refresh/polling of an already open page or same-fragment re-selection requirement found. Current direct request, actual route change and explicit new reload behave as observed. Do not characterize this as a scheduler defect, and do not introduce speculative periodic polling. If separately required, specify and test existing-view freshness as its own behavior.

Independent QA should rerun original schedule assertions with actual new browser navigation or explicit reload, fresh public HTTP list/detail and staff status during the exposure window. This diagnostic is supporting developer evidence, not independent QA and not a 100% SRS/Figma claim.
