# QA4 Admin developer verification (R8)
 
**Status:** Scoped developer live regression passed. Independent black-box QA retest remains required.
 
- Frozen input: R7 `9cefccb1eaa3251e68354bf8a61ac97c62e0c1fd`.
- Admin repair source checkpoint: `9bb164bf3838f97b418f7cf5ca79c87e54b4be38`.
- Combined R8 developer tree: exact R7 restore plus authorized QA4 overlays; the three admin files were checked against the baseline and exact branch Git blob hashes/modes. Synchronized R8 Rust API binaries were verified by backend owner.
- Test: `frontend/tests/admin-split-browser.cjs`; real Chromium, Vite live mode, Rust API, disposable PostgreSQL/Redis fixture, localhost only.
- Actual result: exit 0; no page errors or horizontal overflow at 1440 and 390 px. JavaScript syntax also passed.
 
| Regression | Actual verification |
|---|---|
| ORD-FUL-001 / AS-08 | Two variants from same ProductModel were ordered, split and shown in their respective fulfillment groups with exact historical variant label, SKU, and allocated quantity. Dark group reschedule did not relabel the other group. |
| ORD-ADM-DTL-001 / ORD-CAN-001 | Cancellation available while all groups prepare. A separate staff session completed Natural group, leaving Dark preparing. A stale cancellation attempt got actual server HTTP 409; UI preserved denial, reconciled fresh projection, closed confirmation and removed invalid action. Both desktop/mobile fresh loads omitted cancellation. |
| Immutable order/history | After rejected cancellation, persisted status, purchase line snapshots, checkout snapshot, fulfillment history and buyer receipt matched expected unchanged values. |
 
Actual terminal output:
 
```
Developer synthetic API ready
PASS staff split group immutable SKU/variant/quantity, independently rescheduled group, stale 409 reconciliation, authoritative cancellation eligibility after reload, unchanged purchase history and receipt, 1440/390
```
 
No backend policy change or optimistic transition was introduced by this admin patch. No independent QA result or Figma visual-equivalence claim is made here.
