# R11 independent black-box Saved Pack regression
Frozen a26d27a558f338d0ff183c30c9e1de257328d463; actual supported staff and customer product UI, isolated runtime port 5203. Two authorized synthetic shoppers at 390 and 1440, actual guest contextual auth each product, no source/dev test/DB/Redis access. ENG-SAV-001/006/008/009, Catalog semantic invariants §4.

21 scoped actual UI observations PASS. Fixed Finish-only `qa-r11-fixed-red` and dimensional Pack-only `qa-r11-dim-pack` normal staff published SKUs, price 120,000 each, stock 8. Both saved before current master rename/composition 4→6. After current same-master edit both widths show `Quy cách: Bộ 6 QA Saved · 1 bộ gồm 6 chiếc` exactly once per card; dimensional card doesn't also duplicate label as generic Biến thể. Fixed retains independent Red variant label. Each direct Add from saved produces one sellable pack, current label + six physical pieces, current 120,000; saved selection membership remains exactly one. Before save qty2 PDP used to exercise context; SavedList desired quantity is optional in canonical contract and direct Add leads one sellable pack. Exact add API/checkout quote SKU still not verified by this run; no preexisting historical order fixture; independent R10 covered historical immutability only. Original Figma raster absent, no visual parity certification. Width embedded in each case description (outer 1440 default runner argument; product contexts explicitly resized).

Observed JSON evidence (actual synthetic rendered lines, no secrets):

```json
[
  [
    1440,
    "390 fixed contextual auth returned selected PDP",
    "PASS",
    "/products/qa-fixed-saved"
  ],
  [
    1440,
    "390 dimensional contextual auth returned selected PDP",
    "PASS",
    "/products/qa-dim-saved"
  ],
  [
    1440,
    "1440 fixed contextual auth returned selected PDP",
    "PASS",
    "/products/qa-fixed-saved"
  ],
  [
    1440,
    "1440 dimensional contextual auth returned selected PDP",
    "PASS",
    "/products/qa-dim-saved"
  ],
  [
    1440,
    "Same supported master current label and quantity persist",
    "PASS",
    ""
  ],
  [
    1440,
    "390 fixed current Pack shown exactly once existing saved card",
    "PASS",
    "QA Fixed Saved Product\n\nSynthetic saved pack regression\n\n120.000₫\nBiến thể: QA Saved Red\nQuy cách: Bộ 6 QA Saved · 1 bộ gồm 6 chiếc\nXem chi tiết và lựa chọn\nThêm vào giỏ hàng\nXóa khỏi danh sách"
  ],
  [
    1440,
    "390 fixed current membership exactly one",
    "PASS",
    ""
  ],
  [
    1440,
    "390 fixed cart current visible Pack",
    "PASS",
    "Đến nội dung chính\nGRIP\n1\nXem đơn\nNgười mua & giao hàng\nGiỏ hàng của bạn\n\nKiểm tra sản phẩm và số lượng trong giỏ hàng.\n\nTóm tắt đơn hàng\n1 bộ\nTạm tính\n120.000 ₫\nGiao/nhận hàng\nTính sau khi chọn dịch vụ\nTạm tính\n120.000 ₫\nSản phẩm\nQA Fixed Saved Product\nQA Saved Red\n1 bộ × Bộ 6 QA Saved\n1 bộ gồm 6 c"
  ],
  [
    1440,
    "390 fixed membership survives Add",
    "PASS",
    ""
  ],
  [
    1440,
    "390 dimensional current Pack shown exactly once existing saved card",
    "PASS",
    "QA Dim Saved Product\n\nSynthetic saved pack regression\n\n120.000₫\nQuy cách: Bộ 6 QA Saved · 1 bộ gồm 6 chiếc\nXem chi tiết và lựa chọn\nThêm vào giỏ hàng\nXóa khỏi danh sách"
  ],
  [
    1440,
    "390 dimensional current membership exactly one",
    "PASS",
    ""
  ],
  [
    1440,
    "390 dimensional cart current visible Pack",
    "PASS",
    "Đến nội dung chính\nGRIP\n1\nXem đơn\nNgười mua & giao hàng\nGiỏ hàng của bạn\n\nKiểm tra sản phẩm và số lượng trong giỏ hàng.\n\nTóm tắt đơn hàng\n1 bộ\nTạm tính\n120.000 ₫\nGiao/nhận hàng\nTính sau khi chọn dịch vụ\nTạm tính\n120.000 ₫\nSản phẩm\nQA Dim Saved Product\n1 bộ × Bộ 6 QA Saved\n1 bộ gồm 6 chiếc\nXóaLưu để "
  ],
  [
    1440,
    "390 dimensional membership survives Add",
    "PASS",
    ""
  ],
  [
    1440,
    "1440 fixed current Pack shown exactly once existing saved card",
    "PASS",
    "QA Fixed Saved Product\n\nSynthetic saved pack regression\n\n120.000₫\nBiến thể: QA Saved Red\nQuy cách: Bộ 6 QA Saved · 1 bộ gồm 6 chiếc\nXem chi tiết và lựa chọn\nThêm vào giỏ hàng\nXóa khỏi danh sách"
  ],
  [
    1440,
    "1440 fixed current membership exactly one",
    "PASS",
    ""
  ],
  [
    1440,
    "1440 fixed cart current visible Pack",
    "PASS",
    "Đến nội dung chính\nGRIP\nKhám phá\nBộ sưu tập\nVề GRIP\nTìm kiếm\n1\nXem đơn\nNgười mua & giao hàng\nThanh toán\nKiểm tra & đặt\nGiỏ hàng của bạn\n\nKiểm tra sản phẩm và số lượng trong giỏ hàng.\n\nTóm tắt đơn hàng\n1 bộ\nQA Fixed Saved Product\nQA Saved Red\n1 bộ × Bộ 6 QA Saved\n1 bộ gồm 6 chiếc\n120.000 ₫\nTạm tính\n1"
  ],
  [
    1440,
    "1440 fixed membership survives Add",
    "PASS",
    ""
  ],
  [
    1440,
    "1440 dimensional current Pack shown exactly once existing saved card",
    "PASS",
    "QA Dim Saved Product\n\nSynthetic saved pack regression\n\n120.000₫\nQuy cách: Bộ 6 QA Saved · 1 bộ gồm 6 chiếc\nXem chi tiết và lựa chọn\nThêm vào giỏ hàng\nXóa khỏi danh sách"
  ],
  [
    1440,
    "1440 dimensional current membership exactly one",
    "PASS",
    ""
  ],
  [
    1440,
    "1440 dimensional cart current visible Pack",
    "PASS",
    "Đến nội dung chính\nGRIP\nKhám phá\nBộ sưu tập\nVề GRIP\nTìm kiếm\n1\nXem đơn\nNgười mua & giao hàng\nThanh toán\nKiểm tra & đặt\nGiỏ hàng của bạn\n\nKiểm tra sản phẩm và số lượng trong giỏ hàng.\n\nTóm tắt đơn hàng\n1 bộ\nQA Dim Saved Product\n1 bộ × Bộ 6 QA Saved\n1 bộ gồm 6 chiếc\n120.000 ₫\nTạm tính\n120.000 ₫\nGiao/n"
  ],
  [
    1440,
    "1440 dimensional membership survives Add",
    "PASS",
    ""
  ]
]
```
