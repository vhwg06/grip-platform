# Hosted QA infrastructure attempt (release6; not executed/verified)

Frozen candidate `acf89a0fc854db565cd49e562d9ab06cfadf5f53`. Private validation branch commit `e1b0585c1906b643c289dcd348a08b6e4c13af6f` defines a bounded one-shot workflow that builds the exact candidate, runs PostgreSQL17/Redis8 and production live frontend/Rust on loopback with synthetic roles, and executes the archived independent visual transition script from `b11c00bcb7662ceec300c447bddd4ad5a08fe2ae` under a separate unprivileged QA account. It includes an explicit sanitized artifact allowlist. The intended runner is not yet proven.

- Run: [51942523475](https://github.com/vhwg06/grip-platform/actions/runs/51942523475), job 160596079647.
- Observed queued for several minutes, then status completed / conclusion failure.
- Job step summaries empty; logs fetch returned BlobNotFound (404); artifact list empty.
- Therefore there is **no evidence of job execution, browser/API smoke, independent QA output or downloadable artifact**. The cause is unknown; do not infer runner quota or billing. No retry, cancellation of other jobs or scheduler bypass.
- Local exact runtime-required fallback restored in a separate workspace under scoped approvals; this is the chosen route until hosted execution is verifiable.

The original workflow configuration remains on the private validation branch for later authorized retry if compute becomes available. Never claim hosted runner success until actual steps, live UI/API smoke, independent test output and downloadable sanitized artifact are confirmed. This evidence note contains no credentials or runtime logs.
