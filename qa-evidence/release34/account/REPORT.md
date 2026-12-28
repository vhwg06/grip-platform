# R34 staff Customer directory guidance
Frozen b5e8a012f880bf8f340f4a1f1ee02d06ebb57a03. Canonical ACC-ADM-CUS-001/002/004, Account future-only profile and historical Order ownership. Existing source-derived refs 838:1815 no-results, 838:1819/849:2813 edit from Foundation composite 838:1810, no original source transfer. Existing standard authorized synthetic staff/customer data, ordinary actual UI/network only. No edits saved, status/password/business/order/review/outbound, no implementation/dev tests/DB/cache/launcher introspection, no identity probing.

**34/34 scoped current observations PASS**.
- Staff known synthetic human-name query via visible search, actual GET /api/v1/admin/accounts?q=QA%20Customer 200, only intended QA Customer appears. One obvious synthetic no-match query QA-NOMATCH-FIXTURE-TEST GET200; same state resized and observed at720,390,1440. Exact source “Không tìm thấy khách hàng phù hợp.”, “Kiểm tra lại tên, email hoặc số điện thoại.”, actual “Xóa tìm kiếm” visible once, no customer rows. White bordered guidance card restored. Reset focusable; ordinary keyboard Enter clears query, actual GET /api/v1/admin/accounts?q= 200, both existing customers restored, actual focus returns search INPUT labeled Tìm khách hàng. No writes.
- Existing normal customer detail link then unsubmitted staff edit at390/720/1440. Exact source future/history note “Thông tin này được dùng cho các lần mua sau.” and “Đơn hàng đã tạo sẽ không thay đổi.” visible. Actual name and phone controls, Lưu/Hủy, canonical email static in detail header (no editable Email field, not claiming readonly input). Hủy returns known identity/status and edit affordance, zero Account writes all widths. Whole scoped read-only flow zero customer/business mutations. No actual historical order readback claim.

Actual full document dimensions and screenshots:
|State|Viewport|Document|Actual full screenshot SHA256|
|---|---|---|---|
|no-result720|720×580|720×774|4aaab1136eea97a811bc577af3b9b1d71002621b855fcfd7ffc43b546e680b8e|
|no-result390|390×620|390×865|805e01b87dde16e914eb00f277498261ff6bf116d2de6900eb0f9d455c4f8455|
|no-result1440|1440×900|1440×900|59cc7a74225358d9fbf58e5c1a5b19abd01c812fe39480a71eb16e73c55b9112|
|reset-list720|720×580|720×762|ff64a8e887a0038cbcc3edfe9d54af147c0048f51049ed5aecc8e1f0e436af91|
|edit390|390×760|390×1002|429e84e289b4555e7d08e5a090829099f5a86483bb8d4a12496906aad2aa6c03|
|edit720|720×760|720×891|8e381cbe4e20ba46d4c799b7d469a72cd99e2893f4063fb2590d0ab7af58d201|
|edit1440|1440×1040|1440×1040|c278b56cfff7805766a1d3ca352b7e7841599e53db52c685e84b4fb8176b17ab|

All captured widths no horizontal overflow. R33 copy/reset residual closed. Structural visual comparison remains qualified: expanded shared staff nav and inline editor versus compact derived source, e.g. no-result720 now document774 vs derived580, edit390 document1002 vs derived760 (actual title y342). Source-specific guidance card/notes present but vertical geometry differs, natural scrolling remains. Do not erase supported navigation/controls or invent editable email; no global picture parity claim. Local actual screenshots and safe metadata /workspace/shared/grip-qa-results/account-r34-staff-guidance/. No original source bytes/private identifiers/credentials archived.
