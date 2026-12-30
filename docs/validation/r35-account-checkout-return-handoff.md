# ACC-CHK-007: Checkout sign-in return
Candidate: 33e888e8049f4cdae6386c75ac2c6025c84be3bc. Requirements baseline: grip-store 924e743193d7d2b0eb4e9253d05fc4c4542243db, Account/02-grip-account-srs.md, ACC-CHK-007.

Status: UNTESTED. Developer handoff only. This is not a product change, executed test, acceptance result, or pixel-parity claim. The guest delivery step offers a contextual sign-in link, and the destination is allowed by the sign-in return handler. Source inspection did not establish a failure to patch or actual draft retention. The prior Saved-destination sign-in run cannot establish Checkout behavior.

## Independent black-box run
1. Confirm the running product identifies as the candidate above. Use only a local, disposable synthetic customer with known test login and a default address different from the guest draft. Do not create an order, make a payment or send anything externally. If that environment is not ready, record BLOCKED, not FAIL.
2. At 390px and 1440px, begin each run signed out via normal storefront navigation. Add an available variant in a distinguishable quantity. Capture the visible SKU/variant, quantity, line amount and unchanged cart total.
3. Open Checkout's buyer/delivery step. Enter distinctive synthetic buyer name, phone, recipient, street address and note. Choose an available zone/service/slot. Record the values and delivery charge displayed before leaving.
4. Open the guest sign-in link from Checkout itself. Sign in via the UI; do not paste a return URL or revisit Checkout manually. Record the actual landing route, step and visible authentication state.
5. Compare every captured field, cart line, delivery option, charge and note on the returned step before touching controls. An existing nonempty draft address must not be replaced by the saved default. Record differences individually, distinguishing a legitimate current-availability change from data loss. Stop before order placement.
6. Retain paired before/after browser captures with the candidate, viewport and synthetic fixture ID; redact credentials and avoid recording sensitive headers. Report this criterion separately from other account destinations. No source, DB or Redis access by QA.
