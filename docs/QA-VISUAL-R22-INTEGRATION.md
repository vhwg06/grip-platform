# Release 22 developer integration

Base R21: `b00340ddda739608a66653c353ac2513c97e1221` (tree `53ffc43de2e1d1c443ea995fd3aaa539261c7b68`). Candidate private branch: `repair/visual-r22-integration`. Each verified small task was checkpointed first; intermediate integrated checkpoint `e34109a9ea01718c0b8dd2978ed0b45276c89c10`.

Final verified owner heads:
- Email snapshot: `f6ac12965b02bf7d384dd16d4f7fa2013678ceef`.
- Order queue and fulfillment: `2a566f4e07fac383af9cee0414cca50bb6fe45f6`.
- Account continuity: `c487f79121de5852cec0dd7c1333250b244be9ae`.
- Review submission timestamp: `a8c8700432ad695aaadcba486600d239bb067281`.

All 23 disjoint changed blobs and 438 required local source/test/spec inputs verified by Git blob SHA and mode, no deletions. Backend source is exactly the verified email owner source (56 build inputs; added migration 0712). The current design source remains separately pinned to user main `3dced1bfc7fa3dbd99e01985a6f1a4cc9b6d1d71`; no merge or change to that branch. Canonical spec bundle retained. No design asset transfer.

## Actual local developer gates

- Rust 27/27, locked compilation. Svelte check 0 errors/0 warnings; FE test 61/61; production LIVE build PASS.
- Existing HTTP acceptance 20/20: acceptance, pickup_address, checkout_repair5, catalog readiness/model/residual/Pack drift/warranty, business drafts/Pack, staff principals/accountbiz, catalog public/dimensions/references, commerce_extra, content, promotions, and enabled/disabled sandbox payment. Additional genuine upgrade from R21 binaries and same isolated PostgreSQL database: prior order null and exact idempotent replay preserved, optional canonical new email immutable, invalid input rolls back before quote consumption, same key plus changed email rejected, owner/staff visibility only, public verified-phone lookup redacted, schema trigger rejects changing both captured and old null contacts.
- Actual synthetic guest Checkout personal COD receipt, 390/1440: entered email reaches the placement request and snapshot; persisted coupon and single order unchanged across reload.
- Actual staff contact browser at 390/1440: captured email partial/case-insensitive search and formatted phone/ref, authorized staff and owner boundaries, legacy null no account inference, redacted public lookup. 
- Actual queue and history browser 390/1440: active-first/All/status, contact/name/ref, owner fulfillment current split/pickup summaries and GET fault/retry. Account localized recent order pending/confirmed status with actual reference/date/total/link both widths.
- Actual combined production-static Review browser 390/1440: original submission time in pending staff queue/detail and local-day filtering, distinct moderation event timestamp, role guard and unchanged public review aggregate/privacy.

Final artifact SHA256: API `868fbdc2f327251624bf5e1539791bb9ff8e319297001bd164169ec4be622764`, provision `527c8d52874e9272fb3d354b9a636cf63d41bac2f39570747eb8c294ccf64522`, static tree `50443f3aa315ea8cd32cd5ccf053285d410b5ac4aa6224acf935f625a0189903` (sorted per-file sha256sum lines from runtime root). Opaque launcher identity and standalone standard/members smoke verified separately against final commit as a runtime release step.

Only authorized isolated fake-data sandbox actions, no real order/payment/shipment/refund/provider/production/email/outbound or real data. No independent QA acceptance claim. Historical pre-R18 warranty test old direct-editor selector remains qualified, not relabeled as PASS. Exact SRS and design acceptance remain independent work.
