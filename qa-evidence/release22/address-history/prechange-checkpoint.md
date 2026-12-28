# R22 actual default A/B and checkout-only C pre-change checkpoint
Exact 3426ea3a0c592a0b0bce924401239c155f278faa, distinct fresh isolated local synthetic customer address task. Primary ACC-DEL-004/005, ACC-CHK-002/003/004/005, ACC-ORD-004. One user-approved local fake COD, no real shipment/payment/customer data/outbound communication. No implementation/dev tests/DB/Redis.
Actual A/B saved entry screenshot shows A badge Mặc định and B explicit Đặt mặc định; naive expected API default key was not exposed in filtered object (harness key mismatch only, actual UI and A prefill independently establish default). Actual checkout A prefill then explicit saved B copy, checkout-only C edited, separate fresh own Account A/B unchanged before completing order. Real COD POST201 once, actual receipt link Xem đơn hàng to canonical own detail GET200 and pre-change snapshot SHA256. Canonical C delivery/name and optional distinct synthetic captured checkout email match, one Mộc SKU and total3,270,000. No duplicate order. Proceeding authorized actual deletion of default A and fresh post-change readback.
```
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

```
