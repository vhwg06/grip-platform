# R21 initial authorized synthetic member purchase
Frozen b00340ddda739608a66653c353ac2513c97e1221; canonical MEM-02 §§9–10,14 / Order P002 Membership. Existing three synthetic active roles actual normal accepted quote and B2B handoff from member, exact owner and read-only member controls. Free local pickup and synthetic COD only. Two initial exploratory harness runs stopped before review/placement due intentional renamed UI controls (cart Tiếp tục; payment Xem lại đơn hàng). No order submitted/placed in either; not product failure. Final corrected exact normal UI action run pending, at most one placement. No external shipment/payment/email, no source, DB/cache, dev tests. Actual initial scoped observations:
```text
CASE ["buyer current authorized member and read-only membership", "PASS", ""]
CASE ["owner valid role and current management", "PASS", ""]
BEFORE_BUYER_MEMBERSHIP [200, [{"id": "SYN-ID-1", "name": "QA Three Member Studio", "status": "active", "role": "member"}]]
SCREEN member-before 70a5b1aa1bd43c979bcc1b96be0ed383d1b19a89281a5be9b6d2c3a14d3292d7
SCREEN quote-issued 9cbde644f703c143edb571a8b1219dc9896ac49b4b1ce9725ec3c1186f66366b
SCREEN quote-accepted de27c37bea402fcbadd08fd15bb30764f216ed1d9294eb46635666870751add3
SCREEN handoff-cart f3f66a84961a69c811127dfa570984761e1c7bcd95cdc874cbf8c8ee159a535b
CASE ["accepted quote actual current business handoff", "PASS", ""]
SCREEN checkout-delivery 7af72d85e25cef99127fcd831705413e0ff1f15dc1864d3d7481466b408a44e1
PAYMENT_CONTROLS [['INPUT', 'radio', '', 'Thanh toán khi nhận hàng\nThanh toán khi nhận đơn hiện tại.'], ['INPUT', 'radio', '', 'Thanh toán mô phỏng (QA, không thu tiền)\nChỉ kiểm thử nội bộ; không thu tiền.'], ['INPUT', 'checkbox', '', 'Tôi đồng ý với phương thức thanh toán và điều kiện đặt hàng đã hiển thị.'], ['BUTTON', 'submit', 'Xem lại đơn hàng', None]]
BLOCKED BEFORE/ON PLACEMENT DO NOT RETRY WITHOUT CHECKPOINT No actual normal payment continuation

```
