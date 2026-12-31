# Commerce / Account / Business Solutions developer regression expansion

Base product `f33de990a7c1d4e4564cee6c59d3df4dd6652291`. This matrix maps the **authored** deterministic tests to the existing SRS and actual executable domain functions. It is not an execution report: no compiler, unit suite, database, service or browser was run by this author. Fresh exact integrated developer gates must establish the result.

SRS authority: [pinned source 924e743](https://github.com/vhwg06/grip-store/tree/924e743193d7d2b0eb4e9253d05fc4c4542243db/test/docs/srs). Existing [acceptance handoff](wave26-commerce-accountbiz-acceptance-handoff.md) and master matrices remain the authoritative frame/QA worklist.

## Rust domain tests (28 added)

| Path | Count | Actual executable behavior / SRS trace |
|---|---:|---|
| `backend/src/promotions.rs` | 9 | PROMO-02 §§6–13, PRO-I01/02/04/05/07, Checkout P001: best single automatic saving and stable tie; inclusive start/exclusive end/invalid state; scoped post-automatic threshold excluding shipping; repeated-line deterministic largest-remainder allocation/conservation; shipping-only benefit; immutable value snapshot after config edit; normalized authoring/scope; unsupported effects/invalid configuration; basket/amount bounds and overflow. Tests call the actual `calculate`/`validate` functions. |
| `backend/src/orders.rs` | 6 | Checkout §§4/25/34/40 and AFS-RET-002–004: distinct variant/selling quantities, duplicate/invalid input/tender shape, typed DTO rejects supplied totals/unit prices, exact historical line/legacy unambiguous fallback, remaining purchased quantity cap (not pack pieces), trimmed Unicode reason. Tests call actual input and extracted return predicates used by the handler. |
| `backend/src/commerce_extra.rs` | 6 | ORD-ACT-001–003/RSC-001–004 and AFS-MIS/DMG/PART/QLT/WAR: split per-line conservation; foreign/duplicate/excess/all-removed split rejection; current version/eligible date change; delivery vs pickup lifecycle and stale guard; supported issue/exact purchased quantity; known active fulfillment prevents missing-item escalation while other intents require delivery. Tests call extracted existing predicates/allocation function, no transition executed. |
| `backend/src/commerce_quote.rs` | 3 | Checkout §§16/20/22/25/40, P003: sorted stable exact historical Pack/variant/selling quantity projection, changed Pack/price/quantity/variant changes projection, deterministic inclusive capped date window. Dates are possible window only, not available capacity. |
| `backend/src/business.rs` | 4 | BUS-02 §§4–13/19: supported request types and bounded Unicode intake; exact proposal selections/batch limits; checked line multiplication and total addition; current proposal/share/revision/quotation-decision stages. Tests call actual validation/price/state helpers; quote expiry and membership access remain DB-owned. |

One narrow arithmetic correction: proposal pricing previously used unchecked `price * quantity` before checked addition; `add_proposal_amount` now checks both operations and preserves the existing invalid-total error. Return remaining arithmetic uses checked addition on the already-purchased/used values. No normal amount or eligibility rule is replaced; no claim that existing production data reaches an overflow.

## Frontend developer tests (12 added)

| Discovery path | Count | Behavior / frame-state trace (not a render verdict) |
|---|---:|---|
| `src/features/commerce/buyer-validation.test.mjs` | 4 | Checkout §15/34, ACC-CHK-001–005: real correction-field projection drives Checkout UI, localized errors, corrected fields only, dependent zone/service/slot, pickup no address and current assembly consent. Default/invalid 864:4868/4872 and 878:7784/7832. No DOM/focus/visual test here. |
| `src/features/commerce/order-refresh.test.mjs` | 3 | ORD-ACT/DTL: contradictory terminal snapshots rejected; mixed split remains active until terminal groups; legacy absent groups readable without fabrication. Split 968:5277/5278, completed 968:5281/5282, cancelled 968:5283/5284 and refresh-failure 973:7133/7134. |
| `tests/checkout-read-contract.test.mjs` | 4 | Checkout §25/40 P001 and ORD-DOC: ordered preview input without client price/Pack, quote selected service and explicit current assembly consent, current read errors without hidden retry, receipt historical facts without Catalog re-resolution. Injected in-memory transport only; no actual quote/order/download. Bag 864:4553/4554, revalidation 878:7644/7711, receipt 864:5500/5503. |
| `tests/request-decision.test.mjs` | 1 | BUS-02 §§10–11/19: superseded conflict-recovery read cannot overwrite the subsequent request view; revision requested 1167:920/974, active detail 1100:6/7. Existing loader and decision functions, no actual decision. |

The test paths match the existing Node test discovery globs; fresh integrated execution is pending.

## Explicit limits

Pure tests cannot establish PostgreSQL transaction locking/rollback, last capacity/stock/redemption under concurrency, owner/member authorization against persisted identities, receipt/order immutability after actual mutations, actual payment/provider effects, or real independent UI/API and exact Figma acceptance. Existing candidate-specific hosted and historical evidence must remain separate. No runtime scenario or prior denied action was performed or recreated by this test author.
