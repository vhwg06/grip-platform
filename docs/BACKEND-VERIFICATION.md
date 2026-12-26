# Development verification and remaining operational gates

This is developer evidence. Independent black-box QA is a separate gate and may discover defects. The reference SRS is unchanged; see the source registry and master ledgers under docs.

## Live database/service acceptance

The integrated frozen development build ran against PostgreSQL 17 and Redis 8, each acceptance suite on a fresh isolated fixture database/cache. Neither an in-memory repository nor a browser mock was used.

| Suite | Verified representative behaviors |
|---|---|
| acceptance.py | customer/staff cookie isolation; support read-only; signup excluded; profile and address; saved items; B2B quote and purchase handoff; variant-specific cart/quote/order; immutable snapshots; idempotency; owner scope; cancellation/returns |
| business_drafts_acceptance.py | private draft proposal/quote; explicit publication; revision creates a new version, prior shared history preserved; acceptance creates intent, not an order |
| sandbox_payment_acceptance.py | disabled by default; explicitly enabled local test-only approved/declined attempts; quote/owner binding; decline or mismatch cannot place an order; repeat placement is idempotent; no real payment |
| staff_principals_acceptance.py | individual login; support cannot mutate; last active admin invariant; optimistic update; role/disable session revocation; audit without credentials |
| catalog_dimensions_acceptance.py | typed dimension values; exact identity/canonical tuple; selected generation + independent failures; stable reserved SKU; media and technical projection; default readiness |
| catalog_refs_live.py | reusable master data; hierarchical and typed definitions; uniqueness, revision conflict, deactivation/history; precise unit compatibility; Pack assignment preserves canonical variant identity |
| catalog_public_acceptance.py | public-safe catalog projection; search/paging/filter; default and exact configuration; image and related-item resolution; availability advisory; inventory does not own catalog lifecycle |
| commerce_extra_acceptance.py | private fulfillment/read-only guest lookup; receipt; optimistic rescheduling; staff reschedule and transition; split groups/cancel guard; line-based support and return caps |
| content_acceptance.py | CMS role gates; separate draft/public snapshots; publication lifecycle, version, schedule, taxonomy, private editorial-media preview and public visibility |
| accountbiz-e2e.py | profile, default delivery address and account scoping; membership invitations/role/transfer; saved lists and share/copy; eligible-purchase review/moderation, safe aggregate |
| promotions_live.py | rule and coupon validation; line allocations; checkout reprice and rollback; concurrency at last redemption; idempotency; immutable historical snapshot and shipping discount |

Unit tests and FE type-check/build complement these scenarios; passing representative suites does not replace per-rule, role, concurrency, edge-case and independent QA acceptance.

## Launch and test separately

See repository README and backend README. CI launches separate PostgreSQL/Redis fixtures for each HTTP suite. Compose defaults to **live frontend mode** with a local loopback reverse proxy. The independently exercised browser candidate serves production-built static assets and the actual Rust API; fixtures are synthetic. QA receives named synthetic operators and customers plus the UI/API URLs, never database credentials. Starting a new isolated run resets the sample state without deleting any real data.

## Honest limitations

- No live payment gateway, shipping carrier, tax invoice issuance, email delivery or production identity provider is connected. Sandbox tender and service fixtures are explicitly development-only; actual provider integration needs business/vendor configuration and its own acceptance.
- Fine-grained production RBAC/compliance, operator recovery, rate-limit/load/security scans, backup/restore, deployment resilience and external integration acceptance are not certified here. Staff directory and support role are implemented; bootstrap sign-in can be disabled after provisioning named admins.
- Reference Figma visual access was quota-limited. Frame mappings and screenshots do not certify exact visual matching against inaccessible source exports.
- Independent QA must report reproducible failures to the development team and re-run corrected runtime builds against actual UI/API, SRS and authorized visual sources. This document is not a completion declaration.
