# R11 independent business / membership initial actual UI/API run
Frozen a26d27a558f338d0ff183c30c9e1de257328d463. Isolated existing synthetic members fixture owner/admin/member. No source, DB, dev tests, transactions, or external communications. U-N05/06/07. 8 scoped observations PASS. 1 incomplete harness mis-selected exact consultation labels; actual channel options Tin nhắn/Trực tuyến/Trực tiếp, labels Ghi chú and Kết quả were observed, rerun correct form labels. Not product failure.

Actual sole context distinct owner/admin/member role each HTTP200; no mandatory global business switcher. Owner creates Second Business. Explicit 2 options both in membership account and request chooser. Actual selected Second Business and customer requirement fields persist in linked staff workspace. Account overview 'Yêu cầu tư vấn và báo giá' canonical #/business; request detail same title. Normal issued quote declined via 'Từ chối báo giá'; customer no Accept or Continue and staff proposal/quote/request visibly Đã từ chối, no order created. Staff separate /admin/membership read-only listing both businesses, first 3 members and second 1. Detail inspect and consultation exact notes still pending. Original observations:

```
MEM_OWN_RESPONSE owner [200, [{'name': 'QA Three Member Studio', 'status': 'active', 'role': 'owner'}]]
MEM_OWN_RESPONSE admin [200, [{'name': 'QA Three Member Studio', 'status': 'active', 'role': 'admin'}]]
MEM_OWN_RESPONSE member [200, [{'name': 'QA Three Member Studio', 'status': 'active', 'role': 'member'}]]
CASE [1440, 'U-N06 sole active business visible without global chooser', 'PASS', '']
CASE [1440, 'U-N06 existing first and newly created second selectable business', 'PASS', '']
BUSINESS_CHOOSERS [['Doanh nghiệp đang hoạt động\nChọn doanh nghiệp\nQA Three Member Studio\nQA Second Business', ['Chọn doanh nghiệp', 'QA Three Member Studio', 'QA Second Business']]]
CASE [1440, 'U-N06 contextual explicit second business selected for request', 'PASS', '']
CASE [1440, 'U-N05 persisted customer measurements quantity budget in staff workspace', 'PASS', '']
CASE [1440, 'U-N05 persisted consultation note/outcome', 'FAIL', '']
ACCOUNT_LINKS [('Đến nội dung chính', '#grip-main'), ('GRIP', '#/catalog'), ('Khám phá', '#/catalog'), ('Bộ sưu tập', '#/collections'), ('Về GRIP', '#/content'), ('Tìm kiếm', '#/search'), ('', '#/account'), ('', '#/account/saved'), ('', '#/cart'), ('Tổng quan', '#/account'), ('Đơn hàng', '#/orders'), ('Thông tin giao hàng', '#/account/delivery'), ('Đã lưu', '#/account/saved'), ('Thông tin cá nhân', '#/account/personal'), ('Đăng nhập & bảo mật', '#/account/security'), ('Doanh nghiệp', '#/account/membership'), ('Xem đơn hàng của tôi', '#/orders'), ('Mở danh sách', '#/account/saved'), ('Quản lý địa chỉ', '#/account/delivery'), ('Quản lý', '#/account/personal'), ('Quản lý doanh nghiệp', '#/account/membership'), ('Yêu cầu tư vấn và báo giá', '#/business')]
CASE [1440, 'U-N07 Account continuity enters canonical Business Solutions', 'PASS', '']
CASE [1440, 'U-N07 canonical request detail entered', 'PASS', '']
DECLINE_CONTROLS ['Từ chối báo giá']
CASE [1440, 'U-N05 ordinary declined not accepted or handoff', 'PASS', '']
CASE [1440, 'U-N05 staff shows declined outcome', 'PASS', '']
```
