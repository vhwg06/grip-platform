# R12 U-N10/G41 independent final named-list functional QA PASS
Frozen 14ff433ae5c65e62aafd6a1f41cb2c6da01fa176 tree da520adfe7f9fc1350726cfdc6b4c44a4b22dd07. Primary Engagement ENG-SAV-003/004/006, ENG-SHR-001/002/003/005/006, AS03/04/06/07/08. Actual independent authorized synthetic customer/recipient at 390/1440; no external communications, source, DB/cache, developer tests. No Figma pixel or unrelated scenario signoff.

- AS04 prior named-empty limitation resolved. From named empty screen browse -> PDP save default is expected. Normal default saved card dropdown **Thêm vào danh sách khác**, select existing named list, actual PUT204 exact Mộc Dark and Cella Natural, named count1 and default retained. Repeat copy idempotent, rename retains exact variant. 18 original scoped passing assertions; two exact shared variant checks too early during async catalog load, later settled actual variant confirmed both widths; no product defect.
- Read-only recipient exact settled visible Mộc Dark at 390 and Cella Natural at 1440 with no owner mutation controls. Explicit normal Sao chép danh sách opens Tên danh sách, fill recipient list name and Lưu; actual POST201 both widths. Independent copied named list shows exact variant; revoke original link, fresh visitor can't see source, recipient named copy still intact after reload. Ten final focused checks PASS. Earlier harness attempted copy without completing normal form; corrected, not product failure. 28 completed scoped assertions PASS across substantive runs; no new confirmed defect. Historical order and all untested engagement scope not claimed.

Final actual filtered results; synthetic share IDs aliased, no real data or credentials:
```
RECIPIENT_PRODUCT_LINKS 390 [('Xem chi tiết và lựa chọn', '#/products/moc')]
CASE [1440, '390 recipient populated exact product and read-only controls', 'PASS', '']
CASE [1440, '390 recipient visible exact variant label', 'PASS', 'Đến nội dung chính\nGRIP\nDanh sách được chia sẻ\n\nNgười nhận chỉ xem được các sản phẩm trong danh sách.\n\nQA Copy 390\n1 lựa chọn\nSao chép danh sách\nGhế băng Mộc\n\nGhế băng gỗ tự nhiên.\n\n3.190.000₫\nBiến thể: Gỗ tối\nXem chi tiết và lựa chọn\nThêm vào giỏ hàng']
COPY_POST 390 [(201, 'engagement/shared/SYN-ID/copy')]
CASE [1440, '390 normal copy list preserves same exact variant', 'PASS', '']
CASE [1440, '390 fresh revoked source unavailable', 'PASS', '']
CASE [1440, '390 recipient copied item remains after source revoke', 'PASS', '']
RECIPIENT_PRODUCT_LINKS 1440 [('Xem chi tiết và lựa chọn', '#/products/cella')]
CASE [1440, '1440 recipient populated exact product and read-only controls', 'PASS', '']
CASE [1440, '1440 recipient visible exact variant label', 'PASS', 'Đến nội dung chính\nGRIP\nKhám phá\nBộ sưu tập\nVề GRIP\nTìm kiếm\nDanh sách được chia sẻ\n\nNgười nhận chỉ xem được các sản phẩm trong danh sách.\n\nQA Copy 1440\n1 lựa chọn\nSao chép danh sách\nGhế băng Cella\n\nGhế băng Cella.\n\n3.190.000₫\nBiến thể: Gỗ tự nhiên\nXem chi tiết và lựa chọn\nThêm vào giỏ hàng']
COPY_POST 1440 [(201, 'engagement/shared/SYN-ID/copy')]
CASE [1440, '1440 normal copy list preserves same exact variant', 'PASS', '']
CASE [1440, '1440 fresh revoked source unavailable', 'PASS', '']
CASE [1440, '1440 recipient copied item remains after source revoke', 'PASS', '']

```
