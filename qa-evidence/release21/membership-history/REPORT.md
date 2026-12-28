# R21 G25/U-N06 current historical membership QA PARTIAL/BLOCKED
Frozen b00340ddda739608a66653c353ac2513c97e1221. Canonical MEM-02 §§9–10,14; Order P002 Membership historical placement. Authorized existing synthetic owner/admin/member fixture; no real data, transaction, shipment, provider, email, outbound or production. Only actual normal UI/own observed API; no source/dev tests/DB/cache. Earlier initial two exploratory runs stopped before order review/placement due changed actual control labels; no actual placement. Corrected final run uses one ordinary local synthetic B2B COD free pickup.

Three current completed scoped checks PASS (owner actual role/current management, purchaser actual member/read-only role and own GET200 membership, actual accepted quote and exact business handoff). Real quote staff issued from Mộc Dark qty1, accepted and handoff current business with local pickup 0 fee, final review total 3.190.000₫ and actual buyer member, business and source quote displayed. Actual single enabled Đặt hàng click. The script completed wait for visible Đặt hàng thành công and then timed out waiting visible Xem chi tiết đơn hàng; no canonical order link/ref/API snapshot recorded; no screenshot after success (review screenshot before click only). This is actual success heading observed by successful wait, **not verified canonical historical order snapshot**. No second click or fresh new order attempted. Opaque runner exited and original actual UI context unavailable. Need existing supported persisted synthetic order fixture/live route to continue without a duplicate. Member removal/inactivation and historical post-change readback intentionally **not executed** without current pre-change order snapshot. No historical persistence PASS, no new confirmed product defect: link/control ambiguity after success needs independent actual UI inspection; no claim it was absent. Current scope PARTIAL, prior historical R7/R8 independent results separate, optional invite expiry not tested.

Actual checkpoint logs/screenshot SHA256 (synthetic data aliased; no real contact):
```
CASE ["buyer current authorized member and read-only membership", "PASS", ""]
CASE ["owner valid role and current management", "PASS", ""]
BEFORE_BUYER_MEMBERSHIP [200, [{"id": "SYN-ID-1", "name": "QA Three Member Studio", "status": "active", "role": "member"}]]
SCREEN member-before 70a5b1aa1bd43c979bcc1b96be0ed383d1b19a89281a5be9b6d2c3a14d3292d7
SCREEN quote-issued 9cbde644f703c143edb571a8b1219dc9896ac49b4b1ce9725ec3c1186f66366b
SCREEN quote-accepted de27c37bea402fcbadd08fd15bb30764f216ed1d9294eb46635666870751add3
SCREEN handoff-cart 26c2ce62170f3d22d327951447c8a7c467125ad77f04d3231b9b946630e83874
CASE ["accepted quote actual current business handoff", "PASS", ""]
SCREEN checkout-delivery 0b2bb5f0b73e0870ec0239426788435fa9ce3229903f5c5e0ff4be6e6a34684f
SCREEN checkout-review 61ae879012469d0db62fe2bd030da1cde7594ceafb20e3a52c9d5e27a0caef2c
FINAL_CONTROLS ['Đặt hàng']
BLOCKED BEFORE/ON PLACEMENT DO NOT RETRY WITHOUT CHECKPOINT Locator.wait_for: Timeout 18000ms exceeded.

```
