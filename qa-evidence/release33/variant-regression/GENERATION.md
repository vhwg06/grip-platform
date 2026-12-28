# R33 canonical Generation actual regression

Exact frozen c92b00ed38fce00a33f18613f05e64d621698e65. Independent black-box checks using previously observed normal Catalog Operator HTTP/UI contract, isolated synthetic Drafts, pinned canonical Generation behavior.feature (upstream SRS pin 924e743193d7d2b0eb4e9253d05fc4c4542243db). Actual local runtime, no implementation/developer tests/DB/cache/launcher internals; no hard deletion, product publication, production, cart/order/review/outbound. All canonical Given/When/Then scoped independently on R33.

| ID | Verdict | Actual evidence |
|---|---|---|
| SC-GREEN-GENERATION-001 | PASS | Red/Blue × S/M Draft preview total4, four distinct canonical rows classified allowed status, persisted0. |
| SC-GREEN-GENERATION-002 | PASS | One actual Red/S generated; preview one matching existing and 3 new, persisted1. |
| SC-GREEN-GENERATION-003 | PASS | 101 combos preview200 warning VARIANT_COMBINATION_WARNING, persisted0. |
| SC-GREEN-GENERATION-004 | PASS | 7×11×13=1001 combinations preview422 VARIANT_COMBINATION_LIMIT_EXCEEDED, persisted0. |
| SC-GREEN-GENERATION-005 | PASS | 2×3=6 valid, chose two; only exactly two Inactive variants persisted with matching canonical selections, 4 remain new. |
| SC-GREEN-GENERATION-006 | PASS | Retry exact chosen existing row returns existing and persisted full variant array unchanged. |
| SC-GREEN-GENERATION-007 | PASS | Mixed normal generation request one new valid and missing dimension produces created Inactive and failed MISSING_DIMENSION_VALUE; valid item persists and total increases exactly one, no rollback. |
| SC-GREEN-GENERATION-008 | PASS | 513 selection space; ordinary five finite batches100+100+100+100+99 persisted499; next requested two 422 VARIANT_COMBINATION_LIMIT_EXCEEDED. Persisted499 exact same IDs. |

49 actual supported domain HTTP requests in trace: GET200×19, POST200×18, POST201×5, PUT200×5, POST422×2; ordinary staff sign-in separately. No unexplained error, **8/8 exact canonical Generation scenarios PASS** on R33 only. No other Catalog/SRS or Figma claim. Raw local synthetic trace retained separately; no source, private IDs, credentials or binaries uploaded.
