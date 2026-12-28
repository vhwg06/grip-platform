# R22 independent default-address deletion/history — scoped PASS
Frozen 3426ea3a0c592a0b0bce924401239c155f278faa. Distinct fresh isolated own synthetic address task, not membership/order retry. Canonical Account ACC-DEL-004/005 (default follows explicit rule, another or none; no arbitrary silent replacement), ACC-CHK-002/003/004/005, ACC-ORD-004. No real order/payment/shipping/production/contact/email/data; one user-approved local synthetic COD and no subsequent placement. No source/dev tests/DB/Redis.

Actual 13 scoped observations supported (12 automated PASS and initial guessed default-field assertion corrected through actual UI). Actual Account screenshot shows saved A Mặc định, B Đặt mặc định; actual default A copied into Checkout, explicit B selection replaced draft. Checkout-only C saved only as Checkout draft, separate fresh own Account A/B actual GET200 unchanged. One real local synthetic POST201 and receipt Xem đơn hàng→canonical own GET200; actual C address/name and distinct optional synthetic checkout email match, quantity1 Mộc sku and total3,270,000. Pre-change SHA256 exact projection 7370326618f2d2ff5b9e5a5aa3d4d4952378498c20c81caab71fb53505e32dcf includes ID/code/status/items/total/customer name and email/address/full checkout snapshot/payment. No other order created. Account after order A/B unchanged, no C saved.

Ordinary authorized fake default A deletion via current modal, exact target and displayed existing-order protection, confirmed. Actual fresh own Account API200 only B, unchanged address, no C. Fresh Checkout form displays Nhập mới selected, blank address and recipient rather than auto-prefill B, supporting no default (raw filtered saved response didn't expose default flag, so don't claim exact field shape). Fresh Checkout initiation did not mutate saved B. Actual fresh own orders canonical link and GET200 after A deletion, same SHA256 exact full selected purchase-time projection, including captured email, name, address C, item and total. Historical immutable verified, not merely copy in display. Staff projection not tested, no actor mutation. Initial harness false guessed is_default key not app failure; actual screenshot/default A and functional prefill independently verified.

No new confirmed defect. Scoped SRS behavior PASS, no 100% whole SRS/Figma claim. Exact actual safe observations and screenshot hashes:
```text
SAVED_BEFORE [200, [{"label": "QA Default A", "address": "101 QA Default A"}, {"label": "QA Saved B", "address": "202 QA Selected B"}]]
SCREEN addresses-before a2699ee6a067196bb93d25213829cdb5cd4b47f7694de7b62ec388785abe628e
CASE ["two saved entries default A only", "FAIL", ""]
SCREEN checkout-default-A 13069885e31e5d49f9cde769442b2ed1fe0b44379255fc3acc4638a34febd92b
CHECKOUT_PREFILL_A {"Họ tên": "", "Địa chỉ giao hàng": "101 QA Default A", "Người nhận (nếu khác người mua)": "QA Contact A 0900000221"}
CASE ["actual Checkout prefilled saved default A", "PASS", ""]
SCREEN checkout-copy-choice 5bd4cd9110329cf3aad908aeef47bcd2fc90799751adb33673ffe89e8883178a
CHECKOUT_COPIED_B {"Họ tên": "", "Địa chỉ giao hàng": "202 QA Selected B", "Người nhận (nếu khác người mua)": "QA Contact B 0900000222"}
CASE ["actual explicit B copy", "PASS", ""]
SAVED_DURING_CHECKOUT_C [200, [{"label": "QA Default A", "address": "101 QA Default A"}, {"label": "QA Saved B", "address": "202 QA Selected B"}]]
CASE ["C draft does not mutate A/B before order", "PASS", ""]
SCREEN checkout-review-C 4a38c3efa9ce79f3f0e1cf4de736b7a58d9144782843723f5af3d82b5532a01c
CASE ["review exact checkout-only C", "PASS", ""]
SCREEN placed-once 6b28e956a258590bfd3a30c456802d63942ca8c892aaddffe58191ec76449d18
PLACEMENT_RESPONSES [["POST", 201, "orders"]]
SCREEN order-C-before-delete b1e6a27b4bc15e62c8f48ce4fd208ad4fe32d9b0ab27a682045a505638566962
PLACED_C_BEFORE_SAFE {"sha256": "7370326618f2d2ff5b9e5a5aa3d4d4952378498c20c81caab71fb53505e32dcf", "keys": ["id", "code", "status", "total_vnd", "items", "customer_name", "customer_email", "delivery_address", "checkout_snapshot", "payment_method"], "delivery_is_C": true, "captured_email_matches": true, "name_is_C": true, "items_count": 1, "total_vnd": 3270000, "sku_moc": true}
CASE ["actual canonical order C and optional email captured", "PASS", ""]
SAVED_AFTER_ORDER_C [200, [{"label": "QA Default A", "address": "101 QA Default A"}, {"label": "QA Saved B", "address": "202 QA Selected B"}]]
CASE ["checkout C not implicitly saved and A/B unchanged", "PASS", ""]
DEFAULT_DELETE_CONFIRM_TEXT "Xóa thông tin giao hàng?\n\nThông tin QA Default A sẽ bị xóa khỏi các lần mua sau.\n\nĐơn hàng đã tạo sẽ không thay đổi.\n\nHủy\nXóa thông tin"
SCREEN default-A-delete-confirm 87cc6ee5ba7d34eb86e5bf6da6523708901350d552ebe4247fb1bc2727d3ef77
SAVED_AFTER_DEFAULT_DELETE [200, [{"label": "QA Saved B", "address": "202 QA Selected B"}]]
CASE ["default A removed only, B retained", "PASS", ""]
CASE ["no implicit default replacement", "PASS", ""]
FRESH_SAVED_AFTER_DELETE [200, [{"label": "QA Saved B", "address": "202 QA Selected B"}]]
CASE ["fresh Account same saved B and no default", "PASS", ""]
SCREEN order-C-after-default-delete b1e6a27b4bc15e62c8f48ce4fd208ad4fe32d9b0ab27a682045a505638566962
PLACED_C_AFTER_SAFE {"sha256": "7370326618f2d2ff5b9e5a5aa3d4d4952378498c20c81caab71fb53505e32dcf", "keys": ["id", "code", "status", "total_vnd", "items", "customer_name", "customer_email", "delivery_address", "checkout_snapshot", "payment_method"], "delivery_is_C": true, "captured_email_matches": true, "name_is_C": true, "items_count": 1, "total_vnd": 3270000, "sku_moc": true}
CASE ["historical placed C, email, SKU and total exact unchanged", "PASS", ""]
SCREEN fresh-checkout-after-default-delete e78dd03d85bcce019e963ca94a3827d8c400ed9e96215bf3829480ed51c0611e
FRESH_CHECKOUT_NO_DEFAULT {"Họ tên": "", "Địa chỉ giao hàng": "", "Người nhận (nếu khác người mua)": ""}
CASE ["fresh Checkout no arbitrary surviving B prefill", "PASS", ""]
SAVED_AFTER_FRESH_CHECKOUT [200, [{"label": "QA Saved B", "address": "202 QA Selected B"}]]
CASE ["fresh checkout initiation does not mutate Account saved B/default", "PASS", ""]

```
