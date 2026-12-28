# Current R22 G29 final merchandise unit contention/recovery

Candidate 3426ea3a0c592a0b0bce924401239c155f278faa. Real Chromium independent 390/1440 synthetic shoppers, local published two-variant stock fixture (Limited/default stock1, 120000; Alternate stock10, 130000).
- Actual public PDP both shoppers selected Limited SKU qa-r22-one and quantity1, two actual quotes200 each exact independent line (qa-r22-one, qty1, 120000).
- Two normal actual "Đặt hàng" UI confirmations concurrently: 201 with one local fake accepted order identity, total200000 incl delivery80000; 409 with no order identity and error “Cấu hình không còn đủ số lượng.” Loser review explicitly invalid quote.
- Fresh independent PDP same exact SKU displays “Tạm hết hàng. Kiểm tra lại” and “Hết hàng”, no normal Add-to-cart control for depleted choice; variant still selectable for viewing.
- Losing existing cart retains Limited qty1, 120000, explicit “Sản phẩm đang hết hàng.” Actual visible Xóa removes this exact line; actual cart empty state displayed.
- Shopper then selects same ProductModel's in-stock Alternate, actual cart shows Alternate only qty1, 130000. Fresh current Checkout quote200 exact qa-r22-alt, qty1, unit130000, total210000 with delivery. Stopped before second order.

PASS current last merchandise unit, one accepted local order/no duplicate, losing-cart exact removal and alternate valid quote. No real order, payment, shipment, provider, production or external action; no personal/fixture IDs retained.
