# R19 Account/B2B targeted independent QA PASS
Frozen 7a6f10bc3a5ea617c6674c16b3dd775b4a81e341 tree db387cfb9a75434a57430108dc3167ce0f4cfde5. Source pin main 3dced1bfc7fa3dbd99e01985a6f1a4cc9b6d1d71 direct user verified. Six scoped native original IDs actual compared; product 1101:192/193 and focused modal 1080:21183/1079:21039/838:1450/840:2147. Synthetic local fixture only, no real transaction/order/outbound contact/email/production/private data. No implementation/dev tests/DB/Redis. Original bytes not uploaded. No exact Figma parity.

## Product source
See product-prestart.md for actual normal Mộc Dark qty2 and typed fixed Pack4/Red qty2 producer guest sign-in. R18 direct form bypass now fixed: dedicated prestart contains exact product/variant/SKU/quantity, valid Back href, Chưa tạo yêu cầu/Bắt đầu yêu cầu and no submit. Start step=intake retains source/variant/qty2, source card and correct form quantity, Back to prestart; no request submission. Actual typed Pack detail describes 2 selling packs each 4 pieces separately. Legacy native H840/900 fits. Original source panel + explicit CTA structure now close, extra real SKU/qty and shared header differ. No fresh defect.

## Focused modals and ordinary mutations
17/17 scoped actual checks passed. Owner row direct remove/change controls absent. Actual role modal current Admin and new Member cards, explicit consequence/owner invariant and descriptive confirmation, no-op current role disabled. Focus begins Hủy, a Tab remained in dialog; Escape closes/restores trigger and zero mutations, explicit cancel zero mutations; actual intended Admin→Member PATCH204 persisted and respective own role read-only. Remove third synthetic member actual focused dialog target, access loss and historical personal/order preservation message, sole-owner guard; Escape and cancel zero mutations, actual DELETE204 persisted, owner retained, removed synthetic person own Account remains authenticated. Address delete foreground white modal/dark scrim, red rgb(163,57,44) button, historical placed order unchanged explanation; Hủy focus, Escape trigger restored, zero mutations, cancel preserved address, actual intended fake address DELETE204 reload persisted. No historical order fixture established or new order placed: displayed historical promise verified, actual before/after historical order snapshots not measured this round.
Visual retake compared exact originals: role/remove dedicated focused cards and clear consequence/actions now achieved; actual scrim and background header vs original standalone foreground, actual current role direction/target fixture differ. Native foreground controls fit while background document scroll heights remain. 838:1450 desktop native720×560 actual stacked full-width bottom actions vs original row-aligned smaller actions; mobile840:2147 near original full-width red button and lower content, background scrim less opaque and actual words bold. These small styling differences recorded, not blocker; no pixel equivalence. R18 critical buried confirmation and misleading destructive CTA remedied. No broad Figma or untested role/historical gates certified.

## Actual evidence
```text
OWNER_ACTIONS []
CASE ['owner row no direct role change/remove', 'PASS', '']
ROLE_MODAL_FOCUS ['BUTTON', 'Hủy', None, True]
CAPTURE {"id": "1080:21183", "state": "actual owner opens role confirmation, no mutation", "route": "/account/membership", "viewport": [390, 720], "sizes": {"width": 390, "height": 720, "scrollWidth": 390, "scrollHeight": 1334}, "screenshot_sha256": "962ba543663c9ce6591ba5f577264458d957b3285f42fe522171f40b92623e24", "full_sha256": "a747b1a17a0df5d84439625cdd2d3e1d11dcdd352c1546db17a4268524d2288d"}
CASE ['role modal focused and visible', 'PASS', '']
CASE ['role modal keyboard stays within dialog', 'PASS', '']
CASE ['no-op current role submit disabled', 'PASS', '']
CASE ['Escape closes focused confirmation and does not mutate', 'PASS', "{'focus': ['BUTTON', 'Đổi vai trò', None], 'mutation_delta': []}"]
CASE ['explicit cancel role confirmation no mutation', 'PASS', '[]']
ROLE_MUTATION_REAL [['PATCH', 204, 'membership/businesses/SYN-ID/members/SYN-ID']]
CASE ['intended admin→member persisted and corresponding own role read-only', 'PASS', '']
REMOVE_MODAL_FOCUS ['BUTTON', 'Hủy', None, True]
CAPTURE {"id": "1079:21039", "state": "actual member remove confirmation prior mutation", "route": "/account/membership", "viewport": [390, 620], "sizes": {"width": 390, "height": 620, "scrollWidth": 390, "scrollHeight": 1334}, "screenshot_sha256": "b0d93eeecd2144df7b6c1f3e20bf062350bb3be22ca832a909ad98c17492ff18", "full_sha256": "c2ae4c384e35556fc95021f22b94569aecb34da4cc81f0502caacf6a0079ef52"}
CASE ['remove modal focused and visible', 'PASS', '']
CASE ['Escape closes focused confirmation and does not mutate', 'PASS', "{'focus': ['BUTTON', 'Xóa', None], 'mutation_delta': []}"]
CASE ['explicit cancel removal no mutation', 'PASS', '[]']
REMOVE_MUTATION_REAL [['DELETE', 204, 'membership/businesses/SYN-ID/members/SYN-ID']]
CASE ['intended synthetic third removed and owner retained', 'PASS', '']
CASE ['removed member own account survives', 'PASS', '']
ADDRESS_DELETE_MODAL_FOCUS ['BUTTON', 'Hủy', None, True]
CAPTURE {"id": "838:1450", "state": "actual own fake saved delivery modal before mutation", "route": "/account/delivery", "viewport": [720, 560], "sizes": {"width": 720, "height": 560, "scrollWidth": 720, "scrollHeight": 560}, "screenshot_sha256": "2a446e75d4e1b3831792f4f4e94078ddb9fd36fdc7238719e32c6da31f6b0dab", "full_sha256": "2a446e75d4e1b3831792f4f4e94078ddb9fd36fdc7238719e32c6da31f6b0dab"}
CAPTURE {"id": "840:2147", "state": "actual own fake saved delivery modal before mutation", "route": "/account/delivery", "viewport": [390, 600], "sizes": {"width": 390, "height": 600, "scrollWidth": 390, "scrollHeight": 600}, "screenshot_sha256": "03067716b4b211d32bf6fc83db4095bdea3ea1c67c71b12de352ed73c65c35e6", "full_sha256": "03067716b4b211d32bf6fc83db4095bdea3ea1c67c71b12de352ed73c65c35e6"}
CASE ['address delete modal focused', 'PASS', '']
DELETE_BUTTON_RENDERED_STYLE {'background': 'rgb(163, 57, 44)', 'color': 'rgb(255, 255, 255)'}
CASE ['Escape closes focused confirmation and does not mutate', 'PASS', "{'focus': ['BUTTON', 'Xóa', None], 'mutation_delta': []}"]
CASE ['address retained after Escape', 'PASS', '']
CASE ['explicit cancel address confirmation no mutation and preserved', 'PASS', '']
ADDRESS_MUTATION_REAL [['DELETE', 204, 'me/addresses/SYN-ID']]
CASE ['explicit intended fake address deletion persisted', 'PASS', '']
ROLE_MODAL_TEXT Đổi vai trò thành viên

Cập nhật vai trò trong doanh nghiệp này.

QA Other Customer
Vai trò hiện tại: Quản trị viên
Vai trò mới
Quản trị viên (Admin)
Có thể chọn
Thành viên (Member)
Đang chọn

Chủ sở hữu không đổi vai trò trực tiếp. Chuyển quyền sở hữu là bước riêng.

Sau khi xác nhận:
QA Other Customer thành Thành viên.

Chủ sở hữu và Quản trị viên có thể đổi vai trò Quản trị viên/Thành viên.

Hủy
ADDRESS_MODAL_TEXT Xóa thông tin giao hàng?

Thông tin QA R19 Local Address sẽ bị xóa khỏi các lần mua sau.

Đơn hàng đã tạo sẽ không thay đổi.

Hủy
Xóa thông tin
DELETE_BUTTON_RENDERED_STYLE {'background': 'rgb(163, 57, 44)', 'color': 'rgb(255, 255, 255)'}
Xóa thành viên?

QA Third Customer sẽ không còn quyền truy cập doanh nghiệp.

Tài khoản cá nhân và lịch sử đơn hàng không bị xóa.

Chủ sở hữu không thể bị xóa trong phiên bản này.

Hủy
Xóa thành viên

```
