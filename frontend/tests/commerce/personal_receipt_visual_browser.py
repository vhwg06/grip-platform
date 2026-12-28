"""One explicit local synthetic guest COD order, same receipt at native source viewports."""
import os,sys,json
from pathlib import Path
from datetime import datetime,timedelta
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
url=os.environ["QA_WEB_URL"].rstrip("/")
assert urlsplit(url).hostname in ("127.0.0.1","localhost")
assert "--place-fake-cod" in sys.argv,"Explicit isolated fake COD test opt-in required"
screens=Path.cwd()
def button(p,name):return p.get_by_role("button",name=name,exact=True)
def go(p,path):p.goto(url+"/#/"+path)
def list_orders(p):
 result=p.evaluate("""async()=>{const r=await fetch('/api/v1/orders');return{ok:r.ok,body:await r.json()}}""")
 assert result["ok"] and isinstance(result["body"],list)
 return result["body"]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ["CHROMIUM"],headless=True,args=["--no-sandbox"])
 staff=b.new_page(viewport={"width":1440,"height":900},locale="vi-VN")
 go(staff,"admin/promotions")
 staff.get_by_label("Email quản trị",exact=True).fill(os.environ["QA_STAFF_EMAIL"])
 staff.get_by_label("Mật khẩu quản trị",exact=True).fill(os.environ["QA_STAFF_PASSWORD"])
 button(staff,"Đăng nhập").click()
 expect(staff.get_by_role("heading",name="Khuyến mãi",exact=True)).to_be_visible(timeout=15000)
 staff.get_by_role("link",name="Tạo khuyến mãi",exact=True).first.click()
 staff.get_by_role("textbox",name="Tên nội bộ",exact=True).fill("QA personal receipt local only")
 staff.get_by_role("textbox",name="Mã khuyến mãi",exact=True).fill("GRIP10")
 staff.get_by_role("spinbutton",name="Giá trị giảm (%)",exact=True).fill("5")
 now=datetime.now()
 staff.get_by_role("textbox",name="Bắt đầu",exact=True).fill((now-timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M"))
 staff.get_by_role("textbox",name="Kết thúc",exact=True).fill((now+timedelta(days=1)).strftime("%Y-%m-%dT%H:%M"))
 button(staff,"Lưu").click()
 expect(button(staff,"Kích hoạt")).to_be_visible(timeout=15000)
 button(staff,"Kích hoạt").click()
 if button(staff,"Xác nhận").count():button(staff,"Xác nhận").click()
 expect(button(staff,"Tắt khuyến mãi")).to_be_visible()
 staff.close()
 p=b.new_page(viewport={"width":1440,"height":1080},locale="vi-VN")
 errors=[];orders_post=[];p.on("pageerror",lambda e:errors.append(str(e)))
 p.on("request",lambda r:orders_post.append(r.url) if r.method=="POST" and r.url.endswith("/api/v1/orders") else None)
 p.set_default_timeout(15000)
 for slug,qty in (("moc",1),("noma",2)):
  go(p,"products/"+slug)
  for _ in range(qty-1):button(p,"Tăng số lượng").click()
  button(p,"Thêm vào giỏ").click()
  expect(p.locator("header a.cart")).to_have_attribute("aria-label",f"Giỏ hàng, {1 if slug=='moc' else 3} sản phẩm")
 p.locator("header a.cart").click()
 expect(p.get_by_role("heading",level=1,name="Kiểm tra đơn hàng",exact=True)).to_be_visible()
 p.get_by_text("Thêm mã",exact=True).click()
 p.get_by_role("textbox",name="Mã khuyến mãi",exact=True).fill("GRIP10");button(p,"Áp dụng").click()
 expect(p.locator(".coupon-resolved").get_by_role("status")).to_contain_text("407.500")
 expect(p.get_by_role("complementary").locator(".total dd")).to_contain_text("7.742.500")
 button(p,"Tiếp tục").click()
 p.get_by_label("Họ tên",exact=True).fill("QA Guest Synthetic")
 p.get_by_label("Email (không bắt buộc)",exact=True).fill("qa-personal@example.invalid")
 p.get_by_label("Số điện thoại",exact=True).fill("0900000002")
 p.get_by_label("Người nhận (nếu khác người mua)",exact=True).fill("QA Synthetic Recipient")
 p.get_by_label("Địa chỉ giao hàng",exact=True).fill("QA local only, no real shipment")
 p.get_by_label("Khu vực nhận hàng").select_option("HCM")
 p.get_by_label("Hình thức nhận hàng").select_option("hcm-delivery")
 p.get_by_label("Lịch khả dụng").select_option(index=1)
 with p.expect_response(lambda x:x.url.endswith("/api/v1/checkout/quote") and x.request.method=="POST") as quoted:
  button(p,"Tiếp tục thanh toán").click()
 assert quoted.value.ok,quoted.value.text()
 snapshot=quoted.value.json()["snapshot"];commercial=snapshot["commercial"]
 assert commercial["regular_merchandise_vnd"]==8150000 and commercial["coupon_discount_vnd"]==407500 and commercial["shipping_vnd"]==80000 and snapshot["total_vnd"]==7822500
 expect(p.get_by_role("heading",name="Thanh toán",level=1,exact=True)).to_be_visible()
 expect(p.get_by_text("Đang tải phương thức…",exact=True)).not_to_be_visible()
 expect(p.get_by_role("radio",name="Thanh toán khi nhận hàng",exact=False)).to_be_checked()
 terms=p.get_by_role("checkbox",name="Tôi đồng ý với phương thức thanh toán và điều kiện đặt hàng đã hiển thị.",exact=True)
 expect(button(p,"Xem lại đơn hàng")).to_be_disabled()
 terms.check();button(p,"Xem lại đơn hàng").click()
 expect(p.get_by_role("heading",name="Kiểm tra và đặt hàng",level=1,exact=True)).to_be_visible()
 expect(p.get_by_role("complementary",name="Tổng đơn hàng").locator(".total dd")).to_contain_text("7.822.500")
 before=len(list_orders(p));assert not orders_post
 with p.expect_response(lambda x:x.url.endswith("/api/v1/orders") and x.request.method=="POST") as placed:
  button(p,"Đặt hàng").click()
 assert placed.value.ok and placed.value.request.post_data_json["payment_method"]=="cod"
 assert placed.value.request.post_data_json["customer_email"]=="qa-personal@example.invalid"
 order=placed.value.json();assert order["customer_email"]=="qa-personal@example.invalid";actual=order["checkout_snapshot"];save=actual["commercial"]
 assert order["total_vnd"]==7822500 and save["coupon"]["code"]=="GRIP10" and save["coupon_discount_vnd"]==407500 and save["shipping_discount_vnd"]==0
 assert actual.get("business") is None and actual.get("handoff") is None
 assert len(list_orders(p))==before+1 and len(orders_post)==1
 def receipt(width,height):
  p.set_viewport_size({"width":width,"height":height});p.evaluate("window.scrollTo(0,0)")
  panel=p.get_by_role("region",name="Đặt hàng thành công",exact=True)
  expect(panel).to_be_visible();expect(p.locator("h1")).to_have_count(1)
  expect(panel.get_by_text(order["code"],exact=True)).to_be_visible()
  expect(panel.locator(".success-order-total dd")).to_contain_text("7.822.500")
  expect(panel.locator(".success-coupon")).to_contain_text("GRIP10 đã áp dụng · tiết kiệm 407.500")
  expect(p.get_by_role("region",name="Ngữ cảnh mua hàng đã xác nhận",exact=True)).to_have_count(0)
  expect(panel.get_by_role("link",name="Xem chi tiết đơn hàng",exact=True)).to_have_attribute("href","#/orders/"+order["id"])
  g=p.evaluate("""()=>{const m=s=>{const e=document.querySelector(s),r=e.getBoundingClientRect(),c=getComputedStyle(e);return{x:r.x,y:r.y,w:r.width,h:r.height,bg:c.backgroundColor,color:c.color,border:c.borderTopColor}};return{width:innerWidth,height:innerHeight,panel:m('.personal-success-panel'),heading:m('#checkout-personal-success-title'),coupon:m('.success-coupon'),cta:m('.success-order-link'),scrollWidth:document.documentElement.scrollWidth,scrollHeight:document.documentElement.scrollHeight}}""")
  r=g["panel"];cta=g["cta"];assert (r["x"],r["y"],r["w"])==((24,136,342) if width==390 else (360,136,720)),g
  assert r["h"]>=(340 if width==390 else 360) and r["bg"]=="rgb(230, 239, 231)" and r["border"]=="rgb(201, 220, 207)",g
  assert g["heading"]["color"]=="rgb(47, 107, 80)" and cta["bg"]=="rgb(36, 33, 29)" and cta["h"]==48 and cta["w"]==(302 if width==390 else 260),g
  assert cta["y"]+cta["h"]<=r["y"]+r["h"] and g["scrollWidth"]==width,g
  p.screenshot(path=screens/f"personal-receipt-{width}-viewport.png")
  p.screenshot(path=screens/f"personal-receipt-{width}-full.png",full_page=True)
  (screens/f"personal-receipt-geometry-{width}.json").write_text(json.dumps(g,indent=2))
  print(f"PASS personal receipt {width}x{height}: panel {r['w']}x{r['h']} at ({r['x']},{r['y']}), real persisted coupon407500, CTA visible",flush=True)
 receipt(1440,680)
 p.set_viewport_size({"width":390,"height":620})
 with p.expect_response(lambda x:x.url.endswith("/api/v1/orders/"+order["id"]) and x.request.method=="GET") as loaded:p.reload()
 assert loaded.value.ok
 persisted=loaded.value.json()
 assert persisted["code"]==order["code"] and persisted["total_vnd"]==7822500 and persisted["checkout_snapshot"]["commercial"]==save and persisted["customer_email"]==order["customer_email"]
 receipt(390,620)
 assert len(list_orders(p))==before+1 and len(orders_post)==1
 p.get_by_role("link",name="Xem chi tiết đơn hàng",exact=True).click()
 expect(p.get_by_role("heading",level=1)).to_be_visible()
 assert p.url.endswith("#/orders/"+order["id"])
 assert not errors,errors
 print("PASS one synthetic personal guest COD, same persisted receipt after reload, exact order detail link, no duplicate",flush=True)
 p.close();b.close()
