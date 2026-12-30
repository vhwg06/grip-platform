"""Real native source coupon visual baseline/candidate, only isolated synthetic cart."""
import os,sys,json
from pathlib import Path
from datetime import datetime,timedelta
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
url=os.environ["QA_WEB_URL"].rstrip("/")
assert urlsplit(url).hostname in ("127.0.0.1","localhost")
candidate="--candidate" in sys.argv
screens=Path.cwd()
def button(p,name):return p.get_by_role("button",name=name,exact=True)
def go(p,route):p.goto(url+"/#/"+route)
def capture(p,w,stage):
 p.evaluate("window.scrollTo(0,0)")
 g=p.evaluate("""()=>{const m=s=>{const e=document.querySelector(s);if(!e)return null;const r=e.getBoundingClientRect(),c=getComputedStyle(e);return{x:r.x,y:r.y,w:r.width,h:r.height,bg:c.backgroundColor,border:c.borderTopColor,text:e.innerText}};return{width:innerWidth,height:innerHeight,panel:m('.coupon-resolved')||m('.coupon.coupon-error'),status:m('.coupon-resolved [role=status]')||m('#coupon-validation'),remove:m('.coupon-resolved button'),summary:m('.summary'),cta:m('.cart-continue'),rows:[...document.querySelectorAll('.summary .rows>div')].map(e=>({label:e.querySelector('dt')?.innerText,amount:e.querySelector('dd')?.innerText,y:e.getBoundingClientRect().y,h:e.getBoundingClientRect().height})),scrollWidth:document.documentElement.scrollWidth}}""")
 p.screenshot(path=screens/f"{stage}-{w}-viewport.png")
 p.screenshot(path=screens/f"{stage}-{w}-full.png",full_page=True)
 (screens/f"{stage}-{w}.json").write_text(json.dumps(g,ensure_ascii=False,indent=2))
 assert g["scrollWidth"]==w,g
 return g
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ["CHROMIUM"],headless=True,args=["--no-sandbox"])
 staff=b.new_page(viewport={"width":1440,"height":1080},locale="vi-VN")
 go(staff,"admin/promotions")
 staff.get_by_label("Email quản trị",exact=True).fill(os.environ["QA_STAFF_EMAIL"]);staff.get_by_label("Mật khẩu quản trị",exact=True).fill(os.environ["QA_STAFF_PASSWORD"]);button(staff,"Đăng nhập").click()
 expect(staff.get_by_role("heading",name="Khuyến mãi",exact=True)).to_be_visible(timeout=15000)
 staff.get_by_role("link",name="Tạo khuyến mãi",exact=True).first.click()
 staff.get_by_role("textbox",name="Tên nội bộ",exact=True).fill("QA native coupon only")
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
 for w in (1440,390):
  p=b.new_page(viewport={"width":w,"height":1080 if w==1440 else 980},locale="vi-VN")
  p.set_default_timeout(15000);errors=[];forbidden=[]
  p.on("pageerror",lambda e:errors.append(str(e)))
  p.on("request",lambda r:forbidden.append(r.url) if r.method=="POST" and any(r.url.endswith(x) for x in ("/api/v1/orders","/api/v1/checkout/quote","/api/v1/checkout/payment-attempts","/api/v1/reviews")) else None)
  for slug,qty in (("moc",1),("noma",2)):
   go(p,"products/"+slug)
   for _ in range(qty-1):button(p,"Tăng số lượng").click()
   button(p,"Thêm vào giỏ").click()
   expect(p.locator("header a.cart")).to_have_attribute("aria-label",f"Giỏ hàng, {1 if slug=='moc' else 3} sản phẩm")
  p.locator("header a.cart").click()
  expect(p.get_by_role("heading",name="Kiểm tra đơn hàng",level=1)).to_be_visible()
  p.get_by_text("Thêm mã",exact=True).click()
  coupon=p.get_by_role("textbox",name="Mã khuyến mãi")
  coupon.fill("WRONG-QA");button(p,"Áp dụng").click()
  expect(p.get_by_role("status").filter(has_text="Mã không hợp lệ")).to_have_text("Mã không hợp lệ. Kiểm tra lại mã rồi thử lại.")
  expect(coupon).to_have_value("WRONG-QA");expect(button(p,"Tiếp tục")).to_be_disabled()
  invalid=capture(p,w,"invalid")
  coupon.fill("GRIP10");button(p,"Áp dụng").click()
  strip=p.locator(".coupon-resolved")
  expect(strip.get_by_role("status")).to_contain_text("407.500")
  expect(button(p,"Tiếp tục")).to_be_enabled()
  total=p.get_by_role("complementary").locator(".total dd" if w==1440 else ".compact-total")
  expect(total).to_contain_text("7.742.500")
  applied=capture(p,w,"applied")
  if w==390:
   button(p,"Xem chi tiết").click();expect(button(p,"Thu gọn")).to_be_visible()
   expanded=capture(p,w,"applied-expanded")
   button(p,"Thu gọn").click()
  else:expanded=applied
  if candidate:
   assert invalid["panel"]["bg"]=="rgb(244, 226, 222)" and invalid["panel"]["border"]=="rgb(233, 181, 170)",invalid
   assert applied["status"]["h"]<20,applied
   assert applied["panel"]["h"]<= (80 if w==390 else 64)+1,applied
   assert applied["panel"]["bg"]=="rgb(229, 239, 232)" and applied["panel"]["border"]=="rgb(200, 220, 207)",applied
   assert any(row["label"]=="Mã khuyến mãi" and "GRIP10" in row["amount"] and "407.500" in row["amount"] for row in expanded["rows"]),expanded
   assert not any("Ưu đãi sản phẩm" in (row["label"] or "") for row in expanded["rows"]),expanded
  p.locator(".cartline").filter(has_text="Ghế băng Mộc").get_by_role("button",name="Tăng số lượng").click()
  expect(strip.get_by_role("status")).to_contain_text("567.000");expect(total).to_contain_text("10.773.000")
  button(p,"Xóa mã").focus();p.keyboard.press("Enter");expect(strip).to_have_count(0);expect(coupon).to_be_focused();expect(total).to_contain_text("11.340.000")
  assert not errors and not forbidden,(errors,forbidden)
  print(f"PASS baseline={not candidate} native coupon {w}: invalid {invalid['panel']['w']}x{invalid['panel']['h']}, applied {applied['panel']['w']}x{applied['panel']['h']}, truthful totals and removal",flush=True)
  p.close()
 if candidate:
  # Normal isolated staff UI authoring of one genuine automatic promotion,
  # then normal cart quote yields BOTH independently authoritative components.
  staff=b.new_page(viewport={"width":1440,"height":1080},locale="vi-VN")
  go(staff,"admin/promotions")
  staff.get_by_label("Email quản trị",exact=True).fill(os.environ["QA_STAFF_EMAIL"]);staff.get_by_label("Mật khẩu quản trị",exact=True).fill(os.environ["QA_STAFF_PASSWORD"]);button(staff,"Đăng nhập").click()
  expect(staff.get_by_role("heading",name="Khuyến mãi",exact=True)).to_be_visible(timeout=15000)
  staff.get_by_role("link",name="Tạo khuyến mãi",exact=True).first.click()
  button(staff,"Giảm giá tự động").click()
  staff.get_by_role("textbox",name="Tên nội bộ",exact=True).fill("QA actual automatic 10 percent")
  staff.get_by_role("spinbutton",name="Giá trị giảm (%)",exact=True).fill("10")
  staff.locator("label").filter(has_text="Áp dụng cho").locator("select").select_option("all")
  now=datetime.now()
  staff.get_by_role("textbox",name="Bắt đầu",exact=True).fill((now-timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M"))
  staff.get_by_role("textbox",name="Kết thúc",exact=True).fill((now+timedelta(days=1)).strftime("%Y-%m-%dT%H:%M"))
  button(staff,"Lưu").click();expect(button(staff,"Kích hoạt")).to_be_visible(timeout=15000)
  button(staff,"Kích hoạt").click()
  if button(staff,"Xác nhận").count():button(staff,"Xác nhận").click()
  expect(button(staff,"Tắt khuyến mãi")).to_be_visible();staff.close()
  for w in (1440,390):
   p=b.new_page(viewport={"width":w,"height":1080 if w==1440 else 980},locale="vi-VN")
   p.set_default_timeout(15000);errors=[];forbidden=[]
   p.on("pageerror",lambda e:errors.append(str(e)))
   p.on("request",lambda r:forbidden.append(r.url) if r.method=="POST" and any(r.url.endswith(x) for x in ("/api/v1/orders","/api/v1/checkout/quote","/api/v1/checkout/payment-attempts","/api/v1/reviews")) else None)
   for slug,qty in (("moc",1),("noma",2)):
    go(p,"products/"+slug)
    for _ in range(qty-1):button(p,"Tăng số lượng").click()
    button(p,"Thêm vào giỏ").click()
    expect(p.locator("header a.cart")).to_have_attribute("aria-label",f"Giỏ hàng, {1 if slug=='moc' else 3} sản phẩm")
   p.locator("header a.cart").click()
   expect(p.get_by_role("heading",name="Kiểm tra đơn hàng",level=1)).to_be_visible()
   p.get_by_text("Thêm mã",exact=True).click();p.get_by_role("textbox",name="Mã khuyến mãi").fill("GRIP10")
   with p.expect_response(lambda r:r.url.endswith("/api/v1/promotions/quote") and r.request.method=="POST" and r.request.post_data_json.get("coupon_code")=="GRIP10") as got:button(p,"Áp dụng").click()
   assert got.value.ok
   q=got.value.json()
   assert (q["regular_merchandise_vnd"],q["automatic_discount_vnd"],q["coupon_discount_vnd"],q["total_vnd"])==(8150000,815000,366750,6968250),q
   strip=p.locator(".coupon-resolved");expect(strip.get_by_role("status")).to_contain_text("366.750")
   expect(p.get_by_role("complementary").locator(".total dd" if w==1440 else ".compact-total")).to_contain_text("6.968.250")
   if w==390:button(p,"Xem chi tiết").click()
   actual=capture(p,w,"combined")
   assert any(row["label"]=="Ưu đãi sản phẩm" and "815.000" in row["amount"] for row in actual["rows"]),actual
   assert any(row["label"]=="Mã khuyến mãi" and "GRIP10" in row["amount"] and "366.750" in row["amount"] for row in actual["rows"]),actual
   assert not errors and not forbidden,(errors,forbidden)
   print(f"PASS native combined actual {w}: gross8150000, auto815000, coupon366750, total6968250, separate genuine rows",flush=True)
   p.close()
 b.close()
