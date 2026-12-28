# R24 Account directory and Membership context
Frozen 3762f93eb19b2fb45959fa59ea08ffb77d0151a4 tree 3391bcf4735c993799afaf008094267641131816. Standard-only opaque runtime, existing synthetic fixtures, no creation or mutation, no source/dev tests/DB/cache/launcher internals. ACC-ADM-CUS-001/002/003 and ACC-PRV-003/005; P002 Account Membership reconciliation §§3/5 and MEM-02 §§4–6.

- Public own signed-in Account overview contains Doanh nghiệp existing navigation, own personal identity remains separate. Actual visible normal membership page at 1440 and 390 reports Chưa có hồ sơ doanh nghiệp; ordinary GET membership/businesses 200, exact list count 0. Empty state consistent. No switcher or role actions exercised because no current business. No account/business/member creation.
- Staff normal customer directory includes existing two synthetic customers. Actual search by known human name "QA Customer" and known synthetic fixture email independently yields only same intended customer, other customer absent, normal observed GET admin/accounts?q=<redacted human query> 200 each. Name and email lookup PASS, phone fixture absent (actual canonical detail displays Chưa có số điện thoại), so phone lookup conditional/unverified. Directory→detail via actual row PASS. Detail visible exact identity/name, email redacted, account state Hoạt động, missing phone, saved delivery section with Chưa có địa chỉ. No unrelated customer data or credentials in visible detail. No edit/disable action taken or probed.
- Admin normal visible Doanh nghiệp menu entry opens business discovery surface "Hồ sơ doanh nghiệp và thành viên · chỉ đọc" and "Không có doanh nghiệp phù hợp.", normal observed GET admin/membership/businesses 200. Empty directory, no existing row/profile/roles/commerce links. No artificial data.
- ACC-ADM-CUS-001 PASS scoped name/email; unsupported phone input fixture limited. ACC-ADM-CUS-002 PASS scoped existing minimal details, empty saved address; populated address not tested. ACC-ADM-CUS-003 conditional, no existing linked order in standard fixture. ACC-PRV-003 visible minimum scoped observed, not broad privacy assertion. ACC-PRV-005 cross-module projection unverified because no existing linked order. Account→Membership route and empty state PASS scoped, populated role/context and Business detail P002 fixture-limited; no current role switch claim.
- Three scripted ordinary lookup/navigation checks PASS plus directly observed empty states. No confirmed defect, no external action or order/review/mutation.

Actual source-independent screenshot SHA256 metadata:
account-hub.png 61346caa7f834e7622245a5041b831da4b707c9c185aa86f97e5f2bcf6fb9353
membership-desktop.png 9d0207253c251b4cf285ce843a315bab0d488cc595b22c2d91212a8d64c31c00
membership-mobile.png dd951f0b0a3f757b0de2c64dccc9495e54ae7f8aeccfff54b94a575501ab32f3
staff-directory.png 5bf7c9fe713c99583e5e461ccf1be705fe6801d53dacf51cc30003bdfd3645cc
staff-lookup-name.png 522db530baa46bcc57e5be3b6c3ad6e113b78211a11696f5d560841b3d75979d
staff-lookup-email.png 5451f4e9f45443050b237437f8b23e860a1713729a0a9fda2b29c177583bff48
staff-business-directory.png 182f933b983be3491348237b1940900ce79ae4ec8e1167fab266fc875a5bb7ba

Private local independent QA results /workspace/shared/grip-qa-results/account-r24-directory/; no raw synthetic email/address/private IDs/credential or original bytes archived. No general parity or complete SRS claim.
