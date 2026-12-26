# Release7 independent QA fixture support (developer provisioning only)

Frozen product commit 9cefccb1eaa3251e68354bf8a61ac97c62e0c1fd, source tree b594589b8fcf5cdf963da4f96fe6073fd6e233f4. No app source or running QA instance changes. This separate launcher uses the existing verified frozen binary/static bundle, synthetic fresh PostgreSQL/Redis per invocation and the same same-origin proxy. The launcher verifies the frozen commit ID. Credentials are random per invocation and never written to the checkpoint. QA child sees only UI/API URLs, synthetic identities (customer, other customer, third customer, admin, support), CHROMIUM path and nonsecret fixture description JSON; no database, Redis or bootstrap credentials. QA must author its own tests using the UI/API/spec only, and must not read fixture implementation or developer verify.py.

Example (local VM; use dedicated free ports, unique output dir):
```sh
QA_FIXTURE_PROFILE=split QA_WORKDIR=/workspace/shared/grip-qa-results/my-lane \
QA_PG_PORT=15530 QA_REDIS_PORT=16430 QA_API_PORT=18130 QA_WEB_PORT=5230 \
bash /workspace/shared/grip-r7-fixture/launch.sh python3 /absolute/independent-qa-script.py
```
Profiles:
- split: actual mixed Natural/Dark SKU COD checkout; initially one HCM delivery group, then authorized staff split through product API into two preparing groups, real capacity allocation. QA_FIXTURE_JSON has order ID, receipt reference, group IDs/exact allocations. QA can progress one group independently and check missing-item routing, cancellation, group/state projections. This is supported post-order staff operation; **not** automatic multi-group checkout.
- capacity: existing synthetic HCM pickup service configured to capacity 1 (otherwise same service/zone, no consumed slots). QA_FIXTURE_JSON selects one currently available slot. Two distinct customer accounts may quote and independently place against same slot. Don't test via DB. Developer verification proved real 201/409 competing order outcomes and winning slot disappeared from options.
- members: actual membership creation and two real in-app invitations accepted by other and third identity; owner/admin/member roles respectively. QA_FIXTURE_JSON includes business ID/name. Customer 3 credentials QA_THIRD_EMAIL/PASSWORD; all existing QA credential variable names preserved.
- Typed media already supported by ordinary staff operations; no synthetic unsupported policy/price/stock state inserted.

G13 limitation: canonical Aftersales/02 §§7,11,12 (AFS-RET-003, QLT-002, WAR-001..004) requires backend policy authority and no universal period, purchase evidence from Order, additional proof/inspection only when actual contract requires, no approval promise from dates. R7 no codified product-specific expiry/proof policy; cannot fabricate policy as fixture. Decide actual adopted policy before testing expiry. G27 provider exceptions conditional, Order/02 §8.3. No actual external payment, carrier, email or external service outage is simulated. Existing sandbox tender is explicit test configuration, not real money.

Developer smoke on frozen R7 actual PG/Redis/API and static serving, sequential fresh fixture invocations: split pass (two groups, owner access, other denied); capacity pass (two authenticated quotes, concurrent order statuses 201 and 409, slot removed); members pass (three distinct role projections). All three child env checks verified no DB/Redis/bootstrap/PG password. These are fixture feasibility checks, not independent QA verdicts.
