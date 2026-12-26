# Independent account QA round 2 — frozen release5

Candidate provided by coordinator: e2a9f57625d0dd3e3de080b2c1dfab11b8b5e057. The opaque launcher printed Frozen GRIP QA ready on allocated web port 5193. Tested real Chromium 158.0.8127.0, desktop 1440×920 and mobile 390×920, Linux. Synthetic users and isolated COD only. Original SRS provenance 924e743193d7d2b0eb4e9253d05fc4c4542243db; no implementation access, no DB/Redis, no developer test read.

**Both previous tickets closed by black-box retest at both widths.**
- QA-MEM-01: owner creates synthetic business, sends member invite, immediately resubmits normalized duplicate uppercase email. Expected 201 then 409, one pending invite, no mistaken success. Actual: one invite; UI displayed “Email này đã có lời mời đang chờ.” and no stale “Đã tạo lời mời trong ứng dụng.” toast. See DUPLICATE screenshots and rendered text.
- QA-BUS-01: staff saves consultation using Tin nhắn for synthetic planning request. Expected Vietnamese status and history; actual staff “Đang tư vấn” and “Tin nhắn”, customer history “Tin nhắn”; no raw async/consulting. Both widths, STAFF_CONSULT and CLIENT_QUOTE evidence.

Additional mobile edge regression (eleven further assertions): selected exact Mộc Dark variant in saved list and cart, retained save after add, owner transfer demotes previous owner, member removal preserves personal account but prevents business context, inactive business cannot initiate, one default address switches correctly, edit persists and prefills checkout, confirmed deletion persists. No unresolved defect was reproduced. The initial address deletion harness missed new “Xóa địa chỉ” confirmation; fixed harness and passed in a fresh rerun.

Additional regression: full request → draft/share proposal v1 ×2 → quote issuance → revision → v2 ×3 retains previous v1 ×2 and superseded quote → issue new quote → accept → real cart company/quote reference and 3 units; account profile and address, invite/member controls, saved list rename, read-only public share and revoke all passed. Checkout with fresh other customer: Mộc COD simulated order → pre-fulfillment no review → staff confirmation/transit/completion → submit 2-star review → hidden from public until approval → independent visitor sees title and 2.0 / 5 → moderation hide removes rating and review. Both widths. Initial old selector/confirmation-timing errors did not constitute product failures; after observing actual labels, executed clean runs successfully.

**Coverage limits:** 207 full-screen references blocked (92 Account + 79 Engagement + 28 Business Solutions + 8 unsectioned Business Solutions). No canonical raster from those frames supplied in round 2. Behavioral proof does not establish visual parity. Not all of the original round-one 53 individual cases rerun, and the 51 viewport-specific assertions below represent 31 unique assertions, not full SRS coverage. Further role/condition combinations, expiration/reconciliation/volume and real-device/browser coverage remain unverified. No unconditional release signoff or claim of 100% implementation.

## Completed assertions

| Viewport | Requirement / assertion | Outcome |
|---:|---|---|
| 1440 | ACC-PUB-003 task hub | PASS |
| 1440 | ACC-PUB-005 profile persists | PASS |
| 1440 | ACC-DEL-002 address persisted | PASS |
| 1440 | MEM-I02 owner | PASS |
| 1440 | QA-MEM-01 duplicate feedback | PASS |
| 1440 | MEM-I05 regular member lacks invitation action | PASS |
| 1440 | ENG-SAV-003/004 create rename | PASS |
| 1440 | ENG-SHR-003 anonymous read only | PASS |
| 1440 | ENG-SHR-006 revoked share no longer available | PASS |
| 1440 | BUS-I01 submit | PASS |
| 1440 | QA-BUS-01 staff localized | PASS |
| 1440 | QA-BUS-01 client localized | PASS |
| 1440 | BUS quote issued | PASS |
| 1440 | BUS-I03 original quote superseded | PASS |
| 1440 | BUS-I03 v1 and v2 separately retained | PASS |
| 1440 | BUS-I05 cart carries quote and company | PASS |
| 390 | ACC-PUB-003 task hub | PASS |
| 390 | ACC-PUB-005 profile persists | PASS |
| 390 | ACC-DEL-002 address persisted | PASS |
| 390 | MEM-I02 owner | PASS |
| 390 | QA-MEM-01 duplicate feedback | PASS |
| 390 | MEM-I05 regular member lacks invitation action | PASS |
| 390 | ENG-SAV-003/004 create rename | PASS |
| 390 | ENG-SHR-003 anonymous read only | PASS |
| 390 | ENG-SHR-006 revoked share no longer available | PASS |
| 390 | BUS-I01 submit | PASS |
| 390 | QA-BUS-01 staff localized | PASS |
| 390 | QA-BUS-01 client localized | PASS |
| 390 | BUS quote issued | PASS |
| 390 | BUS-I03 original quote superseded | PASS |
| 390 | BUS-I03 v1 and v2 separately retained | PASS |
| 390 | BUS-I05 cart carries quote and company | PASS |
| 1440 | ORD-ENG-004 not eligible pre-delivery | PASS |
| 1440 | ENG-REV-008 moderation pending hidden | PASS |
| 1440 | ENG-MOD-003 low rating approved | PASS |
| 1440 | ENG-MOD-005 hidden excluded | PASS |
| 390 | ORD-ENG-004 not eligible pre-delivery | PASS |
| 390 | ENG-REV-008 moderation pending hidden | PASS |
| 390 | ENG-MOD-003 low rating approved | PASS |
| 390 | ENG-MOD-005 hidden excluded | PASS |
| 390 | ENG-SAV-006 saved exact DARK variant | PASS |
| 390 | ENG-SAV-009 cart exact variant | PASS |
| 390 | ENG-SAV-009 saved item remains | PASS |
| 390 | MEM-I02/06 owner transfer | PASS |
| 390 | MEM-I03 removed account remains | PASS |
| 390 | MEM-I03 removed membership cannot initiate business | PASS |
| 390 | MEM-I07 inactive company blocked | PASS |
| 390 | ACC-DEL-005 default switched | PASS |
| 390 | ACC-DEL-003 edit persisted | PASS |
| 390 | ACC-CHK-002 default prefill | PASS |
| 390 | ACC-DEL-004 deleted persisted | PASS |
