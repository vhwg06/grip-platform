"""R17 source-backed real pre-placement checkout stages only, both viewports."""
import os,json
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
url=os.environ["QA_WEB_URL"].rstrip("/")
assert urlsplit(url).hostname in ("127.0.0.1","localhost")
screens=Path.cwd()
def button(p,name):return p.get_by_role("button",name=name,exact=True)
def go(p,route):p.goto(url+"/#/"+route)
def snap(p,name):p.screenshot(path=screens/name,full_page=True)
def total(p,w,n,review=False):
 s=p.get_by_role("complementary",name="Tổng đơn hàng" if review else "Đơn hàng",exact=True)
 expect(s.locator(".total dd" if w==1440 or review else ".compact-total")).to_contain_text(n)
def assert_header(p,w):
 expect(p.get_by_role("link",name="Thoát",exact=True)).to_be_visible()
 assert p.locator("header.grip-header").evaluate("(e)=>e.getBoundingClientRect().height")==64
 expect(p.locator("header a.cart")).to_have_count(0)
 assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ["CHROMIUM"],headless=True,args=["--no-sandbox"])
 for width in (1440,390):
  p=b.new_page(viewport={"width":width,"height":1180 if width==1440 else 900},locale="vi-VN")
  p.set_default_timeout(15000);errors=[];p.on("pageerror",lambda e:errors.append(str(e)));orders_post=[]
  p.on("request",lambda r:orders_post.append(r.url) if r.method=="POST" and r.url.endswith("/api/v1/orders") else None)
  go(p,"account/sign-in")
  p.get_by_label("Email",exact=True).fill(os.environ["QA_CUSTOMER_EMAIL"])
  p.get_by_label("Mật khẩu",exact=True).fill(os.environ["QA_CUSTOMER_PASSWORD"])
  button(p,"Đăng nhập").click()
  # Canonical member's normal business creation; no outbound communication/order.
  p.wait_for_url(lambda u:"sign-in" not in u)
  org=p.evaluate("""async name=>{const r=await fetch('/api/v1/membership/businesses',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({name})});return{ok:r.ok,data:await r.json()}}""",f"QA Checkout {width}")
  assert org["ok"],org
  biz=org["data"]
  for slug,qty in (("moc",1),("noma",2)):
   go(p,"products/"+slug)
   for _ in range(qty-1):button(p,"Tăng số lượng").click()
   button(p,"Thêm vào giỏ").click()
   expect(p.locator("header a.cart")).to_have_attribute("aria-label",f"Giỏ hàng, {1 if slug=='moc' else 3} sản phẩm")
  p.locator("header a.cart").click()
  expect(button(p,"Tiếp tục")).to_be_enabled();button(p,"Tiếp tục").click()
  expect(p.get_by_role("heading",level=1,name="Thông tin người mua và giao hàng" if width==1440 else "Thông tin người mua",exact=True)).to_be_visible()
  assert_header(p,width)
  email=f"qa-checkout-{width}@example.test"
  p.get_by_label("Họ tên",exact=True).fill("QA Checkout Buyer")
  p.get_by_label("Email (không bắt buộc)",exact=True).fill(email)
  p.get_by_label("Số điện thoại",exact=True).fill("123")
  p.get_by_label("Địa chỉ giao hàng",exact=True).fill("QA address")
  # Native required/phone pattern is still enforced.
  button(p,"Tiếp tục thanh toán").click()
  assert p.get_by_label("Số điện thoại",exact=True).evaluate("(e)=>!e.validity.valid")
  p.get_by_label("Số điện thoại",exact=True).fill("0900004321")
  p.locator("#checkout-business").select_option(biz["id"])
  card=p.locator(".purchase-context-card")
  expect(card.get_by_text(f"QA Checkout {width}",exact=True)).to_be_visible()
  card.get_by_role("link",name="Thay đổi ngữ cảnh mua hàng",exact=True).click()
  expect(p.locator("#checkout-business")).to_be_focused()
  p.get_by_label("Khu vực nhận hàng").select_option("HCM")
  p.get_by_label("Hình thức nhận hàng").select_option("hcm-delivery")
  expect(p.locator(".delivery-estimate").get_by_text("Phí dịch vụ dự kiến:",exact=False)).to_contain_text("80.000")
  total(p,width,"8.230.000")
  p.get_by_label("Lịch khả dụng").select_option(index=1)
  slot=p.get_by_label("Lịch khả dụng").input_value()
  expect(p.locator(".delivery-estimate").get_by_text("Lịch đã chọn:",exact=False)).to_contain_text(slot)
  snap(p,f"buyer-{width}.png")
  with p.expect_response(lambda r:r.url.endswith("/api/v1/checkout/quote") and r.request.method=="POST") as quoted:
   button(p,"Tiếp tục thanh toán").click()
  assert quoted.value.ok,quoted.value.text()
  q=quoted.value.json();assert q["snapshot"]["total_vnd"]==8230000 and q["snapshot"]["commercial"]["shipping_vnd"]==80000
  assert q["snapshot"]["business"]["business_name"]==f"QA Checkout {width}"
  expect(p.get_by_role("heading",level=1,name="Thanh toán",exact=True)).to_be_visible()
  assert_header(p,width);total(p,width,"8.230.000")
  term=p.get_by_role("checkbox",name="Tôi đồng ý với phương thức thanh toán và điều kiện đặt hàng đã hiển thị.",exact=True)
  expect(p.get_by_text("Đang tải phương thức…",exact=True)).not_to_be_visible()
  expect(term).not_to_be_checked();expect(button(p,"Xem lại đơn hàng")).to_be_disabled()
  snap(p,f"payment-unchecked-{width}.png")
  term.focus();p.keyboard.press("Space");expect(term).to_be_checked();expect(button(p,"Xem lại đơn hàng")).to_be_enabled()
  snap(p,f"payment-checked-{width}.png")
  button(p,"Xem lại đơn hàng").focus();p.keyboard.press("Enter")
  expect(p.get_by_role("heading",level=1,name="Kiểm tra và đặt hàng",exact=True)).to_be_visible()
  assert_header(p,width)
  progress=p.get_by_role("navigation",name="Tiến trình đặt hàng")
  mobile_note=progress.get_by_text("Xác nhận lần cuối trước khi đặt.",exact=True)
  if width==390:expect(mobile_note).to_be_visible()
  else:expect(mobile_note).to_have_count(0)
  recap=p.locator(".review-recap");expect(recap.get_by_text(email,exact=False)).to_be_visible()
  expect(recap.get_by_text(slot,exact=False)).to_be_visible()
  expect(recap.get_by_text("QA Checkout Buyer",exact=True)).to_be_visible()
  expect(term).to_be_checked();expect(button(p,"Đặt hàng")).to_be_enabled()
  total(p,width,"8.230.000",True)
  if width==390:
   assert p.get_by_role("complementary").evaluate("(s)=>s.getBoundingClientRect().top")>recap.evaluate("(s)=>s.getBoundingClientRect().top")
  term.focus();p.keyboard.press("Space");expect(button(p,"Đặt hàng")).to_be_disabled()
  term.focus();p.keyboard.press("Space");expect(button(p,"Đặt hàng")).to_be_enabled()
  snap(p,f"review-{width}.png")
  # Explicit quick change returns to real context selector, not fake selection.
  p.locator(".purchase-context-card").get_by_role("link",name="Thay đổi ngữ cảnh mua hàng",exact=True).click()
  expect(p.locator("#checkout-business")).to_have_value(biz["id"])
  p.locator("#checkout-business").select_option("")
  expect(p.locator(".purchase-context-card")).to_have_count(0)
  assert not orders_post and not errors, (orders_post,errors)
  print(f"PASS R17 actual buyer/payment/review {width}: email, exact business context and quick change, server fee80k estimate and quote8.23M, terms gates, no placement",flush=True)
  p.close()
 b.close()
