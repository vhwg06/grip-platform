# Wave 29 Account / Membership deterministic regression coverage

Base `2c2c03b2e0fe104fff090883e4086984a815ddb8` (fresh prior developer baseline FE318 / Rust111). **Author checkpoint only:** the following tests are written, not executed by this author. Integrated compiler/unit/build results are separate. No account, password, membership, order, service, DB, browser or external operation was performed.

Authority: [pinned SRS 924e743](https://github.com/vhwg06/grip-store/tree/924e743193d7d2b0eb4e9253d05fc4c4542243db/test/docs/srs), especially Account 02 ACC-PUB-004/005, ACC-DEL-001–005, ACC-SEC-001, Membership P002 and Account↔Checkout ownership. Existing [Wave26 acceptance handoff](wave26-commerce-accountbiz-acceptance-handoff.md) remains the independent UI/API/Figma workload; these unit tests do not certify that workload.

| Path | New deterministic tests | Behavior proved if actual execution passes |
|---|---|---|
| `backend/src/account_extra.rs` | 5 | Profile trimmed Unicode limits and optional contact; address required fields/max/NUL; allowlisted typed profile/address input (no unrelated identity fields); first or explicit new default and 100-entry limit; minimal address projection with public primary flag. Tests use actual handlers' validators/default helper and DTOs. |
| `backend/src/auth.rs` | 2 | Actual password-change input shape inclusive UTF-8 byte bounds (12–128 new, current max128), raw inequality/no trim/normalization. Shape only, not verification or session/authentication. |
| `backend/src/membership.rs` | 2 | Existing assignable roles vs management permission predicate, minimal business chooser projection of current role/status. No account or membership lookup/change. |
| `frontend/tests/account-field-validation.test.mjs` | 4 | Actual live Account field helper used by Profile save: canonical trim, optional phone, exact Unicode scalar bounds, required fields, preserved interior text, invalid NUL/invalid scalar. Invalid form frame priorities 861:3516/843:2364 and 861:3560/843:2366; save/refresh failure remains an independent state. |
| `frontend/tests/business-context-selection.test.mjs` | 4 | Actual chooser selection helper: sole active/default, multiple active require exact preference, inactive/no active/unavailable storage cannot fabricate choice, account preference key is scoped. P002 chooser frame 1079:20978/1109:1004; no real membership or checkout action. |

## Narrow changes

- Backend uses actual extracted profile validation, address default/limit and credential shape helpers, preserving existing wire shape, messages and write/session ordering. Membership guards are unchanged; tests call the existing predicates.
- Live Account forms previously used HTML `maxlength` (UTF-16 units) for a backend `text_in` contract measured in trimmed Unicode scalars. The actual live submit now validates those same scalar field bounds before a write and passes trimmed values; demo form semantics/limits are retained. No address or profile data storage rule changes. New chooser helper is the existing active preference selection policy, without unnecessary preference read when no active business exists.
- All new FE tests are under `frontend/tests/*.test.mjs`, the existing npm runner glob. No test claims actual rendered visual parity, focus, real API failure/rollback, ownership against persisted identities, default concurrency or session invalidation. Those remain candidate-specific runtime evidence, not pure-test conclusions. The previously denied membership-history checkout scenario was not performed or recreated.
