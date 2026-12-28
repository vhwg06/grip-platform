# R33 staff Account/Business directory derived visual QA
Frozen c92b00ed38fce00a33f18613f05e64d621698e65. Existing normal standard synthetic staff/customer data only. ACC-ADM-CUS-001–003, ACC-PRV-003/005, P002 Account Membership reconciliation; ordinary authorized staff list/detail/search and unsubmitted edit cancel only. No customer/Business creation, save, status mutation, password/order/review/outbound, no identity probing, no implementation/dev tests/DB/cache/launcher or new source transfer. Source comparisons existing Foundation-derived composite 838:1810 crops, not individual direct native originals.

16/16 scoped checks PASS.
- Standard customer directory two existing QA customers, actual known human name query GET /api/v1/admin/accounts?q=QA%20Customer 200 filters the other. One obvious QA-NOMATCH-FIXTURE-TEST no-match query GET200, truthful empty, no real identifier probing. Ordinary actual customer name link → existing minimal account detail GET200. Name, account status Hoạt động, synthetic contact and empty addresses visible, no populated order/business fixture to claim projection.
- Staff unsubmitted edit at720/390, visible editable display name and phone; existing email shown static in detail header, not an editable control. Actual Lưu and Hủy visible; no submit. Hủy returns same minimal detail and status. Each open/cancel zero writes. Entire scoped actual Account/Business directory zero mutations.
- Actual staff Business directory GET /api/v1/admin/membership/businesses 200, truthful empty, no ordinary row. 1079:21114/21147 populated detail fixture-limited; no creation/provisioning. Six captured states no horizontal overflow.

|Node,state|Native viewport|Actual full document|Actual native screen SHA256|
|---|---|---|---|
|838:1814 directory default|1440×900|1440×900|5bf7c9fe713c99583e5e461ccf1be705fe6801d53dacf51cc30003bdfd3645cc|
|838:1815 no results|720×580|720×626|cea5968f35361007f643dac17eb34df5b7949583d73c190ac18607545616a6e3|
|838:1817 customer detail|1440×1040|1440×1040|53b6fd31348343e246c316437dadb58f6986b1f9cd6429baeca88d65156e9a05|
|838:1819 unsubmitted edit|720×760|720×789|076b887b95833526484b5a2a50b05d6ff4d5075a9fd0f0ac2af4b7e1b2c88513|
|849:2813 unsubmitted mobile edit|390×760|390×880|5b808900840c776372859a9e2384a80d4e331011e16b7e592f2bc9a287f6617a|
|1079:21063 Business list|1440×900|1440×900|182f933b983be3491348237b1940900ce79ae4ec8e1167fab266fc875a5bb7ba|
|1079:21114/21147 detail|1440×1040 /390×1038|fixture limited|not captured|

## Concrete derived visual/copy residuals
1. 838:1815 same truthful no-match state: source white bordered explanatory card heading “Không tìm thấy khách hàng phù hợp.”, “Kiểm tra lại tên, email hoặc số điện thoại.” and dedicated “Xóa tìm kiếm” reset. Actual compact beige one-line “Không tìm thấy khách hàng.” with existing query and status/filter/search controls. Manual query edit supports recovery, dedicated reset/help/white-card presentation absent. Source header compact; actual document 626 at native580. This is fixture-independent presentation/copy residual, not failure to search.
2. 838:1819 /849:2813 source standalone “Chỉnh sửa thông tin tài khoản”, name/email/phone sample fields, dark Lưu thay đổi, consequence card “Thông tin này được dùng cho các lần mua sau. Đơn hàng đã tạo sẽ không thay đổi.” Actual inline “Thông tin tài khoản” within chosen customer, name/phone editable, email static, small gold Lưu and Hủy, no visible future/history note. Keep actual authorization-supported fields and cancellation; don't invent mutable email from sample. Explicit consequence note and visual hierarchy are concrete. Mobile actual staff admin navigation expanded into several wraps, customer title y342, document880 vs target760; source compact Menu, height/spacing residual. 720 actual document789 vs760. These are structural visual differences, not hidden field loss or broken cancellation.
3. 838:1814 default source dense tabular headings and subtitle, three example customers with different account states/order projections, current actual two active rows name/contact stacked, state/action, separate broad search button, no recent orders. Existing empty Order customer fixture cannot verify populated order projections. Actual no horizontal overflow.
4. 838:1817 detail source multiple distinct identity/profile/delivery/recent-order/business/action panels and labeled status, actual one customer card with name, state, contact and empty delivery section; no existing order/business/phone/address fixture. Missing populated data not a confirmed product failure. Visual card hierarchy and action placement differ.
5. 1079:21063 populated reference Business table with owner/status/member count; actual authorized standard Business directory truthful empty. No populated-pixel or role/detail parity verdict.

Local actual captures and comparison montages /workspace/shared/grip-qa-results/account-r33-directory/. Adjacent safe metadata contains geometry/control and observed HTTP, no original bytes/credentials/private IDs. No broad SRS or Figma parity claim.
