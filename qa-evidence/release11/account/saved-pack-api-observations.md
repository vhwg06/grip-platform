# R11 actual saved Add API evidence, frozen a26d27a558f338d0ff183c30c9e1de257328d463
Independent second fresh run confirms 21 original scoped UI observations and four extra normal API workflow observations (one each product x width). No production, source or DB access. Each isolated saved-card Add generated actual catalog resolve HTTP 200, cart eligibility 200, promotions quote 200 and cart eligibility 200. Actual returned normal response objects supply exact intended SKU and current Pack label, structured base unit chiếc, selling unit bộ, composition quantity6; separate line object carries selling quantity1 and exact consistently repeated synthetic variant ID. Real Cart shows one matching product and one selling pack of six at current 120k. The initial script's automated predicate erroneously insisted SKU/Pack and selling line quantity reside on the same response object; raw observed data below show split response shapes, not a product failure. We do not claim checkout order snapshot/placement or historical immutability was tested in R11; no preexisting fixture, no placement necessary. Original Figma raster unprovided. Exact QA scope PASS, no new confirmed defect.

Raw filtered actual observed responses, synthetic IDs consistently aliased for portability; user contact and secrets omitted.

```text
ACTUAL_CART_RESPONSE fixed 390 POST 200 catalog/products/qa-fixed-saved/resolve
ACTUAL_CART_RESPONSE fixed 390 POST 200 cart/eligibility
ACTUAL_CART_RESPONSE fixed 390 POST 200 promotions/quote
ACTUAL_CART_RESPONSE fixed 390 POST 200 cart/eligibility
NORMAL_QUOTE_SELECTIONS fixed 390 [{"sku": "qa-r11-fixed-red", "pack": "Bộ 6 QA Saved", "pack_details": {"base_unit": "chiếc", "name": "Bộ 6 QA Saved", "quantity": 6, "reference_id": "SYNTHETIC-MASTER-A", "selling_unit": "bộ"}}, {"quantity": 1, "variant_id": "SYNTHETIC-FIXED-VARIANT"}]
CASE [1440, '390 fixed cart current visible Pack', 'PASS', 'Đến nội dung chính\nGRIP\n1\nXem đơn\nNgười mua & giao hàng\nGiỏ hàng của bạn\n\nKiểm tra sản phẩm và số lượng trong giỏ hàng.\n\nTóm tắt đơn hàng\n1 bộ\nTạm tính\n120.000\xa0₫\nGiao/nhận hàng\nTính sau khi chọn dịch vụ\nTạm tính\n120.000\xa0₫\nSản phẩm\nQA Fixed Saved Product\nQA Saved Red\n1 bộ × Bộ 6 QA Saved\n1 bộ gồm 6 c']
CASE [1440, '390 fixed membership survives Add', 'PASS', '']
ACTUAL_CART_RESPONSE dimensional 390 POST 200 catalog/products/qa-dim-saved/resolve
ACTUAL_CART_RESPONSE dimensional 390 POST 200 cart/eligibility
ACTUAL_CART_RESPONSE dimensional 390 POST 200 promotions/quote
ACTUAL_CART_RESPONSE dimensional 390 POST 200 cart/eligibility
NORMAL_QUOTE_SELECTIONS dimensional 390 [{"sku": "qa-r11-dim-pack", "pack": "Bộ 6 QA Saved", "pack_details": {"base_unit": "chiếc", "name": "Bộ 6 QA Saved", "quantity": 6, "reference_id": "SYNTHETIC-MASTER-A", "selling_unit": "bộ"}}, {"quantity": 1, "variant_id": "SYNTHETIC-DIMENSIONAL-VARIANT"}]
CASE [1440, '390 dimensional cart current visible Pack', 'PASS', 'Đến nội dung chính\nGRIP\n1\nXem đơn\nNgười mua & giao hàng\nGiỏ hàng của bạn\n\nKiểm tra sản phẩm và số lượng trong giỏ hàng.\n\nTóm tắt đơn hàng\n1 bộ\nTạm tính\n120.000\xa0₫\nGiao/nhận hàng\nTính sau khi chọn dịch vụ\nTạm tính\n120.000\xa0₫\nSản phẩm\nQA Dim Saved Product\n1 bộ × Bộ 6 QA Saved\n1 bộ gồm 6 chiếc\nXóaLưu để ']
CASE [1440, '390 dimensional membership survives Add', 'PASS', '']
ACTUAL_CART_RESPONSE fixed 1440 POST 200 catalog/products/qa-fixed-saved/resolve
ACTUAL_CART_RESPONSE fixed 1440 POST 200 cart/eligibility
ACTUAL_CART_RESPONSE fixed 1440 POST 200 promotions/quote
ACTUAL_CART_RESPONSE fixed 1440 POST 200 cart/eligibility
NORMAL_QUOTE_SELECTIONS fixed 1440 [{"sku": "qa-r11-fixed-red", "pack": "Bộ 6 QA Saved", "pack_details": {"base_unit": "chiếc", "name": "Bộ 6 QA Saved", "quantity": 6, "reference_id": "SYNTHETIC-MASTER-A", "selling_unit": "bộ"}}, {"quantity": 1, "variant_id": "SYNTHETIC-FIXED-VARIANT"}]
CASE [1440, '1440 fixed cart current visible Pack', 'PASS', 'Đến nội dung chính\nGRIP\nKhám phá\nBộ sưu tập\nVề GRIP\nTìm kiếm\n1\nXem đơn\nNgười mua & giao hàng\nThanh toán\nKiểm tra & đặt\nGiỏ hàng của bạn\n\nKiểm tra sản phẩm và số lượng trong giỏ hàng.\n\nTóm tắt đơn hàng\n1 bộ\nQA Fixed Saved Product\nQA Saved Red\n1 bộ × Bộ 6 QA Saved\n1 bộ gồm 6 chiếc\n120.000\xa0₫\nTạm tính\n1']
CASE [1440, '1440 fixed membership survives Add', 'PASS', '']
ACTUAL_CART_RESPONSE dimensional 1440 POST 200 catalog/products/qa-dim-saved/resolve
ACTUAL_CART_RESPONSE dimensional 1440 POST 200 cart/eligibility
ACTUAL_CART_RESPONSE dimensional 1440 POST 200 promotions/quote
ACTUAL_CART_RESPONSE dimensional 1440 POST 200 cart/eligibility
NORMAL_QUOTE_SELECTIONS dimensional 1440 [{"sku": "qa-r11-dim-pack", "pack": "Bộ 6 QA Saved", "pack_details": {"base_unit": "chiếc", "name": "Bộ 6 QA Saved", "quantity": 6, "reference_id": "SYNTHETIC-MASTER-A", "selling_unit": "bộ"}}, {"quantity": 1, "variant_id": "SYNTHETIC-DIMENSIONAL-VARIANT"}]
CASE [1440, '1440 dimensional cart current visible Pack', 'PASS', 'Đến nội dung chính\nGRIP\nKhám phá\nBộ sưu tập\nVề GRIP\nTìm kiếm\n1\nXem đơn\nNgười mua & giao hàng\nThanh toán\nKiểm tra & đặt\nGiỏ hàng của bạn\n\nKiểm tra sản phẩm và số lượng trong giỏ hàng.\n\nTóm tắt đơn hàng\n1 bộ\nQA Dim Saved Product\n1 bộ × Bộ 6 QA Saved\n1 bộ gồm 6 chiếc\n120.000\xa0₫\nTạm tính\n120.000\xa0₫\nGiao/n']
CASE [1440, '1440 dimensional membership survives Add', 'PASS', '']

```
