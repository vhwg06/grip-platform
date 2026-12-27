# Independent R12 U-N04 split lifecycle

Frozen candidate 14ff433ae5c65e62aafd6a1f41cb2c6da01fa176; authorized disposable existing split synthetic fixture. Actual 1440px Chromium staff and customer UI and own observed canonical Order API. No checkout/new order, no real payment/shipment/refund, no provider action, no source or persistence inspection.

- Initial primary order state "Chờ xác nhận"; both groups preparing; original qty1 MOC-NATURAL and qty1 MOC-DARK, total 6.46m VND.
- Staff confirms the order via normal semantic control, then group1 "Đang vận chuyển" (explicit confirmation), then group1 "Hoàn thành" (explicit confirmation). Group2 remains preparing, with its own actions. Fresh customer detail primary remains "Đã xác nhận" while group1 "Đã hoàn thành" and group2 "Đang chuẩn bị". Neither view portrays order as completed.
- Staff uses separate group2 transit then completion controls. Both roles reload canonical detail: primary "Đã giao", both groups complete, exact distinct SKUs/qty and schedule preserved; staff terminal order has no available status action.
- Payment method is always separate "Khi nhận hàng"/"Thanh toán khi nhận". Actual own canonical API after final completion exposes status "delivered", payment_method "cod", total_vnd 6460000; no paid/refund status fields in this returned projection. No assertion about actual settlement/refund or unsupported payment state. UI does not claim paid merely because delivered.

**PASS scoped for U-N04 split lifecycle and separate payment method, ORD-FUL-001/002, AS-08, §8 concern separation.** Conditional payment/refund outcome fields not present in this sampled UI/API; provider/status transitions not tested. Evidence: U-N04-observations.json direct rendered states and response metadata.
