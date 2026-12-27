# R12 AS04 named populated membership actual UI/API
Frozen 14ff433ae5c65e62aafd6a1f41cb2c6da01fa176. Actual normal synthetic UI; no code/dev tests/DB/cache or external contact. Primary AS04 and ENG-SAV-003–006. 390 and 1440 independently: named default private, exact SKU selection via normal PDP (Mộc Dark / Cella Natural), default saved-card select Thêm vào danh sách khác copies into named, actual own PUT204, default remains and named count1, repeat idempotent, rename retains selection. Recipient read-only controls only copy list and add-to-cart; actual independent normal PDP save preserved after revoke; owner list retained; old share no content. 18 scoped observations passed; two exploratory exact recipient shared variant-prefix checks failed because body was not recorded and wording assumed; focused followup required to distinguish absent variant label vs prefix mismatch. No confirmed functional failure of named assignment. Actual observed data:
```
CASE [1440, '390 new named private', 'PASS', '']
ASSIGN_TARGET_OPTIONS 390 ['Chọn danh sách', 'QA Named 390']
ACTUAL_ASSIGN_RESPONSE 390 PUT 204 engagement/lists/SYN-ID/items/moc?variant_id=dark
CASE [1440, '390 AS04 independent default remains and named count one', 'PASS', '']
CASE [1440, '390 AS03 repeat copy idempotent', 'PASS', '']
CASE [1440, '390 AS04 populated named list exact variant', 'PASS', '']
CASE [1440, '390 rename retains selection', 'PASS', '']
CASE [1440, '390 recipient sees populated exact list read-only', 'FAIL', '']
RECIPIENT_CONTROLS 390 [('', 'Mở menu'), ('Sao chép danh sách', None), ('Thêm vào giỏ hàng', None)]
CASE [1440, '390 recipient independent same variant', 'PASS', '']
CASE [1440, '390 source persists after recipient savings and revoke', 'PASS', '']
CASE [1440, '390 revoked link no source listing', 'PASS', '']
CASE [1440, '390 recipient independent copy survives revocation', 'PASS', '']
CASE [1440, '1440 new named private', 'PASS', '']
ASSIGN_TARGET_OPTIONS 1440 ['Chọn danh sách', 'QA Named 1440']
ACTUAL_ASSIGN_RESPONSE 1440 PUT 204 engagement/lists/SYN-ID/items/cella?variant_id=natural
CASE [1440, '1440 AS04 independent default remains and named count one', 'PASS', '']
CASE [1440, '1440 AS03 repeat copy idempotent', 'PASS', '']
CASE [1440, '1440 AS04 populated named list exact variant', 'PASS', '']
CASE [1440, '1440 rename retains selection', 'PASS', '']
CASE [1440, '1440 recipient sees populated exact list read-only', 'FAIL', '']
RECIPIENT_CONTROLS 1440 [('Sao chép danh sách', None), ('Thêm vào giỏ hàng', None)]
CASE [1440, '1440 recipient independent same variant', 'PASS', '']
CASE [1440, '1440 source persists after recipient savings and revoke', 'PASS', '']
CASE [1440, '1440 revoked link no source listing', 'PASS', '']
CASE [1440, '1440 recipient independent copy survives revocation', 'PASS', '']

```
