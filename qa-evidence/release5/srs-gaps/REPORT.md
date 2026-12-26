# Independent SRS acceptance gap register — GRIP release5

Candidate: `e2a9f57625d0dd3e3de080b2c1dfab11b8b5e057`. Source canonical SRS original commit `924e743193d7d2b0eb4e9253d05fc4c4542243db`; canonical Gherkin extension `grip-qa-spec-bdd-924e743` recovered exact 7 original authored behavior specifications and matching Git blob hashes, separate from implementation/developer tests. Reviewed only original source specifications and independently authored release5 QA reports/evidence. This is a conservative planning crosswalk, not a product signoff, source review, or exhaustive full-spec decomposition.

## Register totals
- 305 explicit requirement/invariant headings, 80 module-qualified named acceptance scenarios, 18 catalog business requirement table rows, 62 exact catalog Gherkin scenario IDs = **465 traceable anchors**.
- 80 PASS (sampled matched independent evidence), 361 UNTESTED (includes partial proof; need exact conditions and outcomes), 4 BLOCKED (fixture missing), 19 CONDITIONAL (scope or supported feature requires governing decision), 1 AMBIGUOUS (IKEA reference applicability vs accepted GRIP Membership reconciliation). No newly verified FAIL in this narrowly mapped register; prior visual mismatch is a separate failed exact-parity gate. Do **not** treat 80/465 as percentage of requirements fulfilled: these anchors overlap, include high-level invariants and scenario IDs, cover only explicitly identifiable primary module records, and do not yet normalize all unnumbered normative clauses/reconciliations. Do not infer 361 untested are missing implementations.
- `inventory.csv`: stable module-qualified keys, kind, exact original source path and line, scenario title, short requirement excerpt, status, actual corresponding evidence and limitation.
- `unnumbered-sections.csv`: separately enumerates primary numbered sections and supporting original documents for clause-level normative decomposition. Section headings are intentionally not counted as test cases or graded pass.
- `NEXT-QA.md`: 28 explicit next scenarios, test ownership lane, priority, fixtures, ordinary UI steps/expected. Begin P0 cross-module and exact BDD scenarios in parallel. Each case requires its own independent evidence.

| Module | PASS | UNTESTED | BLOCKED | CONDITIONAL | AMBIGUOUS |
| --- | ---: | ---: | ---: | ---: | ---: |
| Account | 19 | 38 | 0 | 6 | 0 |
| Aftersales | 4 | 22 | 0 | 8 | 0 |
| BusinessSolutions | 3 | 6 | 0 | 0 | 0 |
| Content | 8 | 80 | 1 | 2 | 0 |
| Engagement | 14 | 64 | 0 | 0 | 0 |
| Membership | 3 | 5 | 0 | 0 | 0 |
| Order | 15 | 62 | 2 | 2 | 0 |
| Promotions | 3 | 5 | 0 | 0 | 0 |
| Catalog | 3 | 77 | 0 | 0 | 0 |
| Checkout | 8 | 2 | 1 | 1 | 1 |
| Total | 80 | 361 | 4 | 19 | 1 |

## Additional actual product evidence
Executed new normal customer journeys in fresh synthetic isolated candidate (HTTP, Chromium 1440×900 for staff promotion UI). Two separately placed real synthetic COD orders belonging to distinct logged-in customers, normal histories exactly one each and disjoint: Order AS-05 PASS. Staff disables used 10% coupon via supported UI, new quote is 409, previously accepted VND 2,951,000 order checkout snapshot and total unchanged: PRO-I07 PASS for sampled disable lifecycle. Seven assertions total (five prerequisite sessions/options plus two new cases). Evidence `cross-journeys.json`, independently authored `cross_journeys.py`; script imports the already preserved independent QA suite from release5 API evidence branch. No credentials embedded; synthetic fixture identifiers only. Scope is ordinary product functional assurance, not exhaustive security.

## Catalog BDD recovery
Original canonical SRS catalog §25 points to `test/modules/catalog/{master-data,product-model,variant,public-query,variant-generation,bulk-variant,product-preview}/behavior.feature`. Exact upstream original-commit Gherkin files now supplied by foundation as specification-only; all 62 distinct scenario IDs and their original names/steps normalized in inventory (no bindings or developer-authored implementation tests). 61 exact BDD scenarios remain to execute/match (some partial existing evidence). MODEL-008 sampled typed publish/public detail is evidence-supported. BR-012/017 readiness/CAS targeted regressions pass, but do not convert the rest of linked BDD scenarios to PASS.

## Next gate
Resolve fixture dependencies for last service capacity, split fulfillment and scheduled failures, confirm provider invoice/receipt capabilities, actual governing policies and scope for conditional requirements. Use canonical reconciliation: GRIP Membership's optional explicit BusinessContext introduces no member-only pricing; Promotions reconciliation does not introduce a loyalty wallet. Do not grade reflected IKEA-only research mechanisms as missing GRIP features. Cross-map all additional normative text to unique acceptance criteria and avoid double count. Explicitly keep original Figma 516 absent full-screen targets blocked and the available nonidentical target comparison failed for exact pixels, with two header crops separately compared. Repeat product QA on new candidate after developer remediation and preserve independent artifacts.
