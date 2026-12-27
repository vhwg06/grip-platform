# R11 independent extended business/member QA
Frozen a26d27a558f338d0ff183c30c9e1de257328d463. Actual isolated authorized synthetic roles through live UI and supported normal API. No source, DB/Redis, real external communications, or order placement. U-N05/06/07 exact planner and canonical BUS-02 §7/8/11, MEM-02 §§5–8,17, Account P003 §3; MEM-04 §§4–5,11 adopted UI guide.

- U-N05 scoped PASS: customer submitted measurements, quantity, budget and business selected from actual chooser; staff saw same linked fields. Staff exact normal consultation form Kênh Trực tuyến / Ghi chú / Kết quả actual POST200; after reload all persisted and operator localized channel; customer's linked detail rendered outcome and localized channel (normal customer API 200 with channel online and outcome, internal note not shown). Ordinary issued quote via actual public Từ chối báo giá, both customer/staff declined, no accept/handoff. No placement. Initial exploratory harness label mismatch corrected in second run, not a product failure.
- U-N06 scoped PASS for current context/role/local invite dedup: actual existing 3 synthetic memberships separate owner/admin/member from personal Account; sole business direct no selector in new request, explicit two choices after owner creates Second Business, chosen Second Business persisted in staff request. Owner/Admin actual management controls, ordinary member read-only; internal GRIP operator separately inspects read-only customer business directory, not part of customer business role membership. The actual UI explicitly states recipient sees invitation after login and **không gửi email tự động**; used only reserved nondeliverable .invalid test recipient and actual in-app action. Case-variant repeat refused clearly 'Email này đã có lời mời đang chờ.' no stale success or duplicate, one pending row after reload. No accepting invitation for nonexistent synthetic recipient; expiry and historical business order after role change not re-exercised current R11, prior exact R7/R8 evidence separate. Admin directory displays raw English role/status tokens despite MEM-04 preferred operator language; cosmetic UI localization deviation P3, functional separation correct. Pending invite not displayed in read-only operator detail in this scoped view; MEM-04 illustrates pending list, but policy-led optional admin support actions not claimed tested; no destructive operation.
- U-N07 PASS scoped desktop+mobile Account overview actual 'Yêu cầu tư vấn và báo giá' -> canonical Business Solutions list -> own real request detail; no duplicate editor/order history in this navigation.

16 completed scoped assertions PASS (first run 8 + corrected mobile 8), plus actual consultation customer projection and sole selector count, no new confirmed functional defect. Admin raw label observation is separate low severity UI localization, not counted functional failure. Figma full-frame originals absent, no parity certification. Broader U-N06 historical/conditional scope PARTIAL, do not overclaim.

Actual filtered second-run evidence (synthetic):
```text
CASE [390, 'U-N06 owner ordinary management and admin manage non-owner; member read-only', 'PASS', '']
CASE [390, 'U-N06 explicit local invite only, no automatic email', 'PASS', '']
CASE [390, 'U-N06 one in-app pending invite created', 'PASS', '']
DUPLICATE_LOCAL_PENDING_COUNT 1
CASE [390, 'U-N06 normalized repeated invitation single persisted pending record', 'PASS', '']
CASE [390, 'U-N06 staff read-only directory shows distinct synthetic members and owner/admin/member roles', 'PASS', '']
CASE [390, 'U-N06 staff operator not a customer business member', 'PASS', '']
SOLE_CONTEXT_SELECTS 0
CONSULT_POST 200 admin/business/requests/SYNTHETIC-REQUEST/consultation
CASE [390, 'U-N05 persisted ordinary channel note and outcome after staff reload', 'PASS', '']
CASE [390, 'U-N07 mobile Account continuity canonical business request', 'PASS', '']
CUSTOMER_CONSULTATION_PROJECTION 200 [{"channel": "online", "outcome": "QA consultation outcome: confirm two benches"}]
Thông tin cá nhân
Đăng nhập & bảo mật
Doanh nghiệp
Đăng xuất
Doanh nghiệp của tôi

Email này đã có lời mời đang chờ.

QA Three Member Studio
Chủ sở hữu
Mở yêu cầu và báo giá
Đổi tên doanh nghiệp
Thành viên
QA Customer
Chủ sở hữu
QA Other Customer
Quản trị viên
Đổi vai trò
Xóa
Chuyển quyền
QA Third Customer
Thành viên
Đổi vai trò
Xóa
Chuyển quyền
Lời mời đang chờ

qa-r11-pending@example.invalid · member

Email người nhận
Vai trò
Thành viên
Quản trị viên
Mời thành viên
Người nhận xem lời mời sau khi đăng nhập; không gửi email tự động.
Ngừng hoạt động doanh nghiệp
staff-business-detail http://127.0.0.1:5203/#/admin/membership/e7497da3-a12f-46dc-9409-08c24043f0ae Đến nội dung chính
GRIP
Sản phẩm
Khuyến mãi
Business Solutions
QA admin
Quản trị
Phiên quản trị
Đăng xuất
Sản phẩm
Danh mục & thuộc tính
Khuyến mãi
Đơn hàng
Checkout
Hậu mãi
Business Solutions
Khách hàng
Doanh nghiệp
Đánh giá
Nội dung
Quyền truy cập
← Doanh nghiệp
QA Three Member Studio

Hồ sơ doanh nghiệp và thành viên · chỉ đọc

Thành viên

QA Customer · owner ·


```
