# R22 G25/U-N06 independent actual historical pre-change checkpoint (PARTIAL)
Frozen 3426ea3a0c592a0b0bce924401239c155f278faa. Distinct fresh isolated R22 existing synthetic members fixture, not a repeat of R21 order. Canonical MEM-02 §§9–10,14 and Order P002 Membership. One user-approved local fake B2B COD, free pickup, no actual payment/shipping/outbound/production data. No implementation, direct DB/cache, dev tests. Actual pre-change canonical order verified (R21 ambiguous readback limitation resolved).

- Actual synthetic authorized member/read-only and owner/current management, accepted quote staff normal Mộc Dark qty1 and business handoff. Actual one local POST201 orders, success screenshot, actual receipt link Xem đơn hàng clicked, canonical own Order detail and normal observed GET200 verified. UI shows purchaser's synthetic name, own order history back link, business at purchase QA Three Member Studio, quotation source, MOC-DARK qty1, regular and total 3,190,000, pickup zero, COD. Actual response capture projects checkout_snapshot.business.business_id/name + handoff.business_ref/quotation_ref/quoted_total/line quoted price, exact SKU and total. Actual checkout customer_email matches the synthetic account email (boolean only, no value in evidence).
- Canonical readback response top-level has no explicit account/member field; projected business/handoff fields have no literal member field path. The script's stricter pre-change guard required explicit member field path and stopped before removal. SRS MEM-02 and Order P002 specify historical meaning and acting account/member reference "where useful"; no required exact schema. This is a harness guard/coverage limitation, not product failure or claim that backend does not preserve identity. Canonical owning personal purchaser and captured buyer email were established, but actual raw ID/member role snapshot not exposed in projected fields. The script's hash redactor also aliased SHA256, so exact safe digest not persisted; screenshot hashes provided. Opaque runtime exited; cannot do post-change readback on this same order without a separately available authorized persisted fixture. No second local placement.
- Current removal/inactive/fresh former purchaser historical readback and exact before-after equality are NOT TESTED; no broad historical gate PASS. Prior R7/R8 evidence remains separate. No further action attempted, no invite expiry inferred. Root may retest with already-existing authorized persisted synthetic order, not duplicate this one.

## Actual evidence (synthetic identifiers aliased, no customer contact or private data)
```text
CASE ["buyer current authorized member and read-only membership", "PASS", ""]
CASE ["owner valid role and current management", "PASS", ""]
SCREEN member-before 70a5b1aa1bd43c979bcc1b96be0ed383d1b19a89281a5be9b6d2c3a14d3292d7
SCREEN quote-issued f2f8bdfbfc7635efaf2dbe00629762b46ea21d1762276e2f088866acfa94312f
SCREEN quote-accepted 3a548dea0d14c6e951ae0d67b791fc249d46412a5c4fa1f6392bbff8c7f70728
SCREEN handoff-cart cd7b7270ebe43fedb3afc6b5e93e670f7ea9bb8eef7bc823a96e230930b5c60f
CASE ["accepted quote actual current business handoff", "PASS", ""]
SCREEN checkout-delivery 8c89659879d88d35ea92ccd55f956ce2e65cfc2663adabd72f646c6972173cb1
SCREEN checkout-review 03b8a0e750a077a185f392622a465d655b80bb5a02434894e1a6ea097d51b140
SCREEN placed-once 8b1a9b2fd8d04ed3544a59013cc5b1ce86ad3d4de4c0c0e9a22c17cb66e5818f
ACTUAL_SUCCESS_LINKS [('Đến nội dung chính', '#grip-main'), ('GRIP', '#/catalog'), ('Xem đơn hàng', '#/orders/SYN-ID-2')]
PLACEMENT_RESPONSES [["POST", 201, "orders"]]
SCREEN historical-own-order-before 647949f7fed1662d8781bb0c6fe9e3264bbcf88f6ac2f295989e9ab4c3adf150
ORDER_BEFORE_SAFE_SUMMARY {"sha256": "SYN-ID-3", "keys": ["id", "status", "total_vnd", "items", "checkout_snapshot", "__captured_email_fields"], "business_name_present": true, "sku_present": true, "total_vnd": 3190000, "member_field_paths": [], "business_field_paths": [".checkout_snapshot.business", ".checkout_snapshot.business.business_id", ".checkout_snapshot.business.business_name", ".checkout_snapshot.handoff.business_ref"], "quote_field_paths": [".checkout_snapshot.handoff.lines.0.quoted_unit_price_vnd", ".checkout_snapshot.handoff.quoted_total_vnd", ".checkout_snapshot.handoff.quotation_ref"]}
ORDER_TOP_LEVEL_KEYS ["can_cancel", "can_return", "checkout_snapshot", "id", "code", "status", "total_vnd", "items", "customer_name", "phone", "customer_email", "delivery_address", "payment_method", "note", "created_at"]
CASE ["actual canonical own historical order business+member+quote+SKU+total captured", "FAIL", ""]
CASE ["captured synthetic member checkout email present", "PASS", ""]
BLOCKED BEFORE/ON PLACEMENT DO NOT RETRY WITHOUT CHECKPOINT Missing exact pre-change snapshot; stop/no mutation

```
