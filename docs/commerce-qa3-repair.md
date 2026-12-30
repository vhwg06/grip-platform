# QA round 3 Commerce remediation – release 7 candidate

Developer regression PASS on the integrated R7 candidate, actual Rust/Axum, disposable PostgreSQL 17 and Redis, live Chromium 390px and 1440px. Independent release 7 black-box QA is still required. Release 6 QA source/evidence was not modified.

## G11 – assembly consent (SRS §33)

- Consent explicitly binds current delivery service, region, date, per-unit fee, and each exact selected product/variant/quantity plus its purchase-line configuration/quantity. Date, fee, relevant SKU/quantity, or service changes revoke stored acceptance; reverting to an old date does not resurrect it. Unaffected selections remain.
- Wire consent is true only when the current fingerprint matches. Before exposing a quote as accepted, compare authoritative service/dates, selected SKU quantities and unit/total assembly fees to consented terms; mismatch requires a new confirmation and fresh options. Existing backend placement consumes the accepted immutable quote snapshot.
- Actual browser test: both widths selected Dark qty2 at 150k/unit, consented Dec 28, 2026, navigated Payment → Review → Edit. Changing to Dec 29 retained Dark qty2 but unchecked the consent and no quote request was sent before reconfirming. Toggling back did not restore acceptance. Reconfirmed Dec 29, completed synthetic COD order; historical snapshot has Dec 29, Dark qty2 and 300k fee.

## R6-API-01 – stale rescheduling and Order action eligibility

- Full authoritative Order and fulfillment projections refresh together after rejected/successful mutation or explicit in-page reload; no partial publish. Mixed inconsistent action snapshots rejected. Cancel and schedule controls locked until refresh succeeds; stale rejection never optimistically changes slot. If either request fails, retain last-known projection with explicit refresh warning and retry.
- Keyed order component fetches once per mount, not on parent object refresh. Regression validates stable initial/final read counts, preventing recursive re-fetch.
- Actual browser test: both widths, stale normal and induced single-projection refresh outage (4/4). Staff confirms Order and starts group transport while customer chooses new date; POST rejects 409; original slot preserved. Header becomes Confirmed, group In transit, stale Cancel/Reschedule controls removed. Manual reload after staff completes group displays Delivered, without browser reload. Partial-refresh outage keeps actions locked; retry fetches both canonical projections.

## Evidence
- `frontend/tests/commerce/assembly_consent_browser.py` PASS 2/2 widths.
- `frontend/tests/commerce/order_refresh_browser.py` PASS 4/4 (two widths × normal/outage), including request-count stability.
- `npm run check`: 0 errors, 0 warnings on integrated overlay after final fix.
- `npm test`: 36/36 across frontend, including 6 new Commerce scoped pure tests.
- Selected synthetic screenshots in `docs/evidence/commerce/qa3/`; all 10 actual local screenshots in new QA evidence directories `commerce/repair7-consent` and `commerce/repair7-order`.
- Product checkpoint: `12c664d23661a80eb0456554275b259949e3c1cd` on `repair/qa3-commerce`. G12 staff case intent is owned by Admin's separate repair branch.

No production or real payment was attempted. Same-day assembly remains the currently configured service commitment; independent provider scheduling is outside the existing contract. Exact Figma visual parity is not claimed.
