"""G11 regression against disposable local API + actual storefront, both widths."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
url=(os.environ.get("GRIP_URL") or os.environ["QA_WEB_URL"]).rstrip("/")
assert url.startswith(("http://127.0.0.1:","http://localhost:"))
screens=Path(os.environ.get("GRIP_SCREENSHOTS",os.getcwd()));screens.mkdir(parents=True,exist_ok=True)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv("CHROMIUM") or None,headless=True,args=["--no-sandbox"])
 for width in (390,1440):
  page=b.new_page(viewport={"width":width,"height":900})
  errors=[];quotes=[];page.on("pageerror",lambda e:errors.append(str(e)))
  page.on("request",lambda r:quotes.append(r.post_data_json) if r.method=="POST" and r.url.endswith("/api/v1/checkout/quote") else None)
  page.goto(url+"/#/products/moc")
  expect(page.get_by_role("heading",name="Ghế băng Mộc",level=1)).to_be_visible()
  page.locator("fieldset").get_by_text("Gỗ tối",exact=True).click()
  page.locator("#purchase-quantity").fill("2")
  page.get_by_role("button",name="Thêm vào giỏ",exact=True).click()
  page.locator("header a.cart").click()
  expect(page.get_by_role("button",name="Tiếp tục")).to_be_enabled()
  page.get_by_role("button",name="Tiếp tục").click()
  page.get_by_label("Họ tên",exact=True).fill("QA assembly")
  page.get_by_label("Số điện thoại",exact=True).fill("0900001234")
  page.get_by_label("Địa chỉ giao hàng",exact=True).fill("QA địa chỉ mẫu")
  page.get_by_label("Khu vực nhận hàng").select_option("HCM")
  page.get_by_label("Hình thức nhận hàng").select_option("hcm-delivery")
  date=page.get_by_label("Lịch khả dụng");date.select_option(index=1);original=date.input_value()
  page.get_by_role("checkbox",name="Lắp đặt Ghế băng Mộc · Gỗ tối",exact=True).check()
  selected=page.get_by_label("Số lượng lắp đặt · Ghế băng Mộc · Gỗ tối")
  expect(selected).to_have_value("2")
  consent=page.get_by_role("checkbox",name="Tôi đồng ý phí và lịch lắp đặt đã chọn.",exact=True)
  consent.check();expect(consent).to_be_checked()
  page.get_by_role("button",name="Tiếp tục thanh toán").click()
  page.get_by_role("checkbox",name="Tôi đồng ý với phương thức thanh toán và điều kiện đặt hàng đã hiển thị.").check()
  page.get_by_role("button",name="Xem lại đơn hàng").click()
  page.get_by_role("link",name="Sửa thông tin giao nhận",exact=True).click()
  expect(consent).to_be_checked()
  date.select_option(index=2);changed=date.input_value();assert changed!=original
  expect(selected).to_have_value("2");expect(consent).not_to_be_checked()
  page.screenshot(path=screens/f"consent-revoked-{width}.png",full_page=True)
  before=len(quotes)
  page.get_by_role("button",name="Tiếp tục thanh toán").click()
  expect(page.get_by_role("heading",level=1,name="Thông tin người mua và giao hàng" if width==1440 else "Thông tin người mua",exact=True)).to_be_visible()
  assert len(quotes)==before,"No quote with stale consent"
  date.select_option(original);expect(consent).not_to_be_checked()
  date.select_option(changed);expect(consent).not_to_be_checked()
  consent.check();expect(consent).to_be_checked()
  with page.expect_response(lambda r:r.url.endswith("/api/v1/checkout/quote") and r.request.method=="POST") as got:
   page.get_by_role("button",name="Tiếp tục thanh toán").click()
  assert got.value.ok,got.value.text()
  snap=got.value.json()["snapshot"]
  page.get_by_role("checkbox",name="Tôi đồng ý với phương thức thanh toán và điều kiện đặt hàng đã hiển thị.").check()
  page.get_by_role("button",name="Xem lại đơn hàng").click()
  expect(page.get_by_text("Lịch lắp đặt (cùng ngày giao): "+changed,exact=True)).to_be_visible()
  page.screenshot(path=screens/f"consent-reconfirmed-{width}.png",full_page=True)
  # QA_WEB_URL visual regression stops before any order placement. The legacy
  # explicit dev harness can still exercise the persisted historical order.
  if "QA_WEB_URL" not in os.environ:
   page.get_by_role("button",name="Đặt hàng",exact=True).click()
   expect(page.get_by_role("heading",name="Đã đặt hàng thành công")).to_be_visible()
   oid=page.url.split("/")[-1]
   order=page.evaluate("async id=>await fetch('/api/v1/orders/'+id).then(r=>r.json())",oid)
   snap=order["checkout_snapshot"]
  else:
   expect(page.get_by_role("button",name="Đặt hàng",exact=True)).to_be_enabled()
  assert snap["assembly_service"]["slot"]==changed
  assert snap["assembly_consent"] and snap["assembly_lines"][0]["variant_id"]=="dark" and snap["assembly_lines"][0]["quantity"]==2
  assert snap["assembly_vnd"]==300000 and not errors,errors
  assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
  print(f"PASS G11 {width}px: consent {original} revoked after date change, no stale quote; reconfirmed {changed}, exact quote Dark qty 2 fee 300000",flush=True)
  page.close()
 b.close()
