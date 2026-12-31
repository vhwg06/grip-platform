# Isolated public UI pilot (manual approval only)

This separate browser lane is **not** the application's Node unit test suite or
a claim of full SRS/Figma completion. The initial approved scope is the small
public/anonymous inventory in [PILOT-CASES.md](PILOT-CASES.md) and exact machine-readable [approved-cases.json](approved-cases.json): 18 named tests (8 storefront, 4 account, 6 content/admin), four blocked-only states. The source starts from the current reviewed main candidate; the product
SHA and Figma subtree are checked again at runtime. No browser or application
test was executed by the setup author.

## Before dispatch

1. Review the exact combined checkpoint (workflow, locked dependencies,
   tests, comparator, and artifact validator), run ordinary developer gates,
   and merge the approved candidate to `origin/main` without changing the
   owner-supplied `figma` tree. Confirm its full 40-character commit SHA.
2. Obtain the pilot coordinator's go-ahead for **one** defined run. On the
   repository Actions page, select **GRIP isolated UI pilot**, branch
   `main`, and the reviewed full main SHA as `expected_sha`. The workflow
   has no push, pull-request, schedule, or automatic retry trigger.
3. Verify the workflow result and job log show that exact candidate commit
   and tree, along with Figma tree
   `34b3565b9725167e1e243b1c21e2dd7933881272`. If an environment,
   permission, browser or fixture fails, stop and record the observed
   blocker; do not disable browser security, switch execution routes to
   evade a denial, or quietly retry on another candidate.

Before installing a browser or starting the product, the workflow verifies the exact reviewed spec/helper Git blob identities and rejects any other test/helper file. The genuine Playwright discovery report (`--list --reporter=json`) must contain exactly these 18 unique approved titles, one project without repeats, retries or static skips/expected failures. No browser/fixture is started for discovery. A scope mismatch stops execution; any deliberate future scope change needs renewed review of the inventory and source. The source identity is checked again just before actual execution.

The workflow runs on a standard GitHub-hosted Ubuntu 24.04 runner, with
Node 24.24.0 and exact npm package versions plus lockfile integrity. Playwright
installs its matching Chromium in the normal supported manner. Chromium
sandboxing stays enabled. The existing Compose setup builds the exact checked
out frontend (live same-origin API) and Rust API, PostgreSQL 17, Redis 8.
A unique disposable project uses private fresh volumes, ephemeral local
development credentials, only loopback HTTP at `127.0.0.1:4173`, requires
`/readyz` readiness, disables sandbox tender and staff bootstrap, and removes
its own disposable fixture at termination. No public URL, tunnel, external
provider, production database, or real account is used. No user secrets are
required. There is no automatic provisioning, order/case/payment/member
creation, real email, or recreation of any previously denied scenario.

This test-only CI lane uses contents-read permissions and no persisted checkout
credentials. The run cap is 45 minutes (browser test cap 15 minutes), one
worker / no retries, and one concurrent pilot group. Standard GitHub-hosted
runner compute in public repositories is [documented as free](https://docs.github.com/en/actions/concepts/billing-and-usage);
artifact/storage limits remain applicable. No larger/paid runner is selected.
Record actual duration from the pilot before estimating a complete suite.

## Evidence and result interpretation

Each actual case records separate **functional**, **visual** and
**accessibility** statuses, plus candidate/Figma identities, declared
SRS/fixture/node, viewport and the exact observed public UI facts. A real
same-state screenshot and reference derivative are distinct assets; pixel
diff metrics are diagnostic, never automatic full-frame design approval.
An unmatched fixture or inaccessible reference is `FIXTURE_BLOCKED` /
`UNTESTED`, not a failure or a pass. The owner-supplied SVG export is not a
native Figma raster capture. Automated axe findings and keyboard assertions
are scoped checks, not a comprehensive accessibility certificate.

Public repository workflow evidence may be visible to repository readers.
Only explicit public/synthetic PNGs and schema-limited JSON are eligible
for upload, validated against exact candidate and Figma identities, reviewed case/lane/node/SRS/fixture and viewport/native frame/scope, PNG hashes and dimensions, and filename/size limits. Passing runner cases must have matching scoped functional observations; explicitly blocked-only cases cannot contain runtime capture or be reported as passes. The validator is an evidence-integrity gate, not independent acceptance. Artifacts have
with 3-day retention; no raw Playwright traces, HAR, DOM, browser logs,
screenshots on runner failure, auth cookies/storage, tokens, headers,
private data, or environment files. Runner-summary JSON is the aggregate
actual runner disposition, not a count of accepted SRS requirements. A
failed artifact validator blocks the upload. No public hosting of reports.

Sources:
- [Playwright CI](https://playwright.dev/docs/ci) and [browser configuration](https://playwright.dev/docs/api/class-browsertype).
- [Playwright visual comparisons](https://playwright.dev/docs/test-snapshots) and [accessibility testing](https://playwright.dev/docs/accessibility-testing).
- [GitHub service containers](https://docs.github.com/en/actions/tutorials/use-containerized-services/use-docker-service-containers) and [artifact access](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/download-workflow-artifacts).
