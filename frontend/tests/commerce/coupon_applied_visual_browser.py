"""Developer R17 checkout shell/cart coupon visual + adjacent live behavior. Isolated synthetic QA only."""
import os,json,re
from pathlib import Path
from datetime import datetime,timedelta
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
BASE=os.environ["QA_WEB_URL"].rstrip("/")
assert urlsplit(BASE).hostname in ("127.0.0.1","localhost")
screens=Path.cwd()
def button(p,name):return p.get_by_role("button",name=name,exact=True)
def go(p,path):p.goto(BASE+"/#/"+path)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ["CHROMIUM"],args=["--no-sandbox"])
 staff=b.new_page(viewport={"width":1440,"height":1080},locale="vi-VN")
 go(staff,"admin/promotions")
 staff.get_by_label("Email quản trị",exact=True).fill(os.environ["QA_STAFF_EMAIL"])
 staff.get_by_label("Mật khẩu quản trị",exact=True).fill(os.environ["QA_STAFF_PASSWORD"])
 button(staff,"Đăng nhập").click()
 expect(staff.get_by_role("heading",name="Khuyến mãi",exact=True)).to_be_visible(timeout=15000)
 staff.get_by_role("link",name="Tạo khuyến mãi",exact=True).first.click()
 staff.get_by_role("textbox",name="Tên nội bộ",exact=True).fill("QA visual coupon")
 staff.get_by_role("textbox",name="Mã khuyến mãi",exact=True).fill("GRIP10")
 staff.get_by_role("spinbutton",name="Giá trị giảm (%)",exact=True).fill("5")
 now=datetime.now()
 staff.get_by_role("textbox",name="Bắt đầu",exact=True).fill((now-timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M"))
 staff.get_by_role("textbox",name="Kết thúc",exact=True).fill((now+timedelta(days=1)).strftime("%Y-%m-%dT%H:%M"))
 button(staff,"Lưu").click()
 expect(button(staff,"Kích hoạt")).to_be_visible(timeout=15000)
 button(staff,"Kích hoạt").click()
 confirm=button(staff,"Xác nhận")
 if confirm.count():confirm.click()
 expect(button(staff,"Tắt khuyến mãi")).to_be_visible()
 staff.close()
 for width in (1440,390):
  p=b.new_page(viewport={"width":width,"height":1080 if width==1440 else 900},locale="vi-VN")
  errors=[];p.on("pageerror",lambda e:errors.append(str(e)));p.set_default_timeout(15000)
  for slug,qty in (("moc",1),("noma",2)):
   go(p,"products/"+slug)
   for _ in range(qty-1):button(p,"Tăng số lượng").click()
   button(p,"Thêm vào giỏ").click()
   # Wait for authoritative pending intent to settle using header's cart count.
   expect(p.locator("header a.cart")).to_have_attribute("aria-label",f"Giỏ hàng, {1 if slug=='moc' else 3} sản phẩm")
  p.locator("header a.cart").click()
  expect(p.get_by_role("heading",name="Kiểm tra đơn hàng")).to_be_visible()
  expect(p.get_by_role("complementary").get_by_text("8.150.000",exact=False).first).to_be_visible()
  desktop=width==1440
  applied_continue="Tiếp tục"
  applied_remove="Xóa mã"
  applied_summary="Đơn hàng"
  applied_total="Tổng tạm tính"
  expect(p.get_by_role("complementary",name="Đơn hàng",exact=True)).to_be_visible()
  if desktop:
   expect(p.get_by_role("link",name="Thoát",exact=True)).to_be_visible()
   expect(p.get_by_role("navigation",name="Điều hướng chính")).not_to_be_visible()
  else:
   expect(p.get_by_role("link",name="Thoát",exact=True)).to_be_visible()
   expect(p.locator("header a.cart")).to_have_count(0)
   toggle=button(p,"Xem chi tiết");expect(toggle).to_have_attribute("aria-expanded","false")
   toggle.focus();p.keyboard.press("Enter")
   expect(button(p,"Thu gọn")).to_have_attribute("aria-expanded","true")
   expect(p.locator("#checkout-summary-details")).to_be_visible()
   button(p,"Thu gọn").focus();p.keyboard.press("Enter")
   expect(p.locator("#checkout-summary-details")).not_to_be_visible()
  p.screenshot(path=screens/f"cart-loaded-{width}.png")
  p.get_by_text("Thêm mã",exact=True).click()
  coupon=p.get_by_role("textbox",name="Mã khuyến mãi")
  coupon.fill("WRONG-QA");button(p,"Áp dụng").click()
  invalid=p.get_by_role("status").filter(has_text="Mã không hợp lệ")
  expect(invalid).to_have_text("Mã không hợp lệ. Kiểm tra lại mã rồi thử lại.")
  expect(coupon).to_have_value("WRONG-QA")
  expect(p.locator(".coupon.coupon-error")).to_be_visible()
  assert invalid.evaluate("(e)=>e.getBoundingClientRect().bottom")<=coupon.evaluate("(e)=>e.getBoundingClientRect().top")
  assert p.locator(".coupon.coupon-error").evaluate("(e)=>getComputedStyle(e).backgroundColor")!=p.locator(".summary").evaluate("(e)=>getComputedStyle(e).backgroundColor")
  expect(button(p,"Tiếp tục")).to_be_disabled()
  expect(p.locator(".coupon-resolved")).to_have_count(0)
  expect(p.get_by_role("heading",name="Kiểm tra đơn hàng",exact=True)).to_be_visible()
  p.screenshot(path=screens/f"coupon-invalid-{width}.png")
  coupon.fill("GRIP10");button(p,"Áp dụng").click()
  strip=p.locator(".coupon-resolved")
  expect(strip.get_by_role("status")).to_contain_text("407.500")
  expect(strip.get_by_role("status")).to_contain_text("GRIP10")
  expect(coupon).not_to_be_visible()
  expect(button(p,applied_continue)).to_be_enabled()
  expect(p.get_by_role("complementary").locator(".total dd" if desktop else ".compact-total")).to_contain_text("7.742.500")
  expect(button(p,applied_remove)).to_be_focused()
  summary=p.get_by_role("complementary",name=applied_summary,exact=True)
  expect(summary.get_by_role("heading",level=2,name=applied_summary,exact=True)).to_have_count(1)
  expect(summary.locator(".total dt")).to_have_text(applied_total)
  if not desktop:expect(summary.locator(".compact-total")).to_be_visible()
  if desktop:
   expect(button(p,"Gỡ mã")).to_have_count(0)
   expect(button(p,"Tiếp tục đặt hàng")).to_have_count(0)

  expected_h1="Kiểm tra đơn hàng"
  expect(p.get_by_role("heading",name=expected_h1,level=1,exact=True)).to_be_visible()
  expect(p.locator("h1")).to_have_count(1)
  expect(p).to_have_title(expected_h1+" · GRIP")
  if desktop:expect(p.get_by_text("Xác nhận sản phẩm, số lượng và giá trước khi tiếp tục.",exact=True)).to_be_visible()
  geom=p.evaluate("""()=>{const rect=s=>{const e=document.querySelector(s),r=e.getBoundingClientRect(),c=getComputedStyle(e);return{x:r.x,y:r.y,w:r.width,h:r.height,bg:c.backgroundColor}};return{header:rect('.grip-header'),summary:rect('.summary'),strip:rect('.coupon-resolved'),cta:rect('.cart-continue'),copy:rect('.cartline .line-copy'),qty:rect('.cartline .qty'),actions:rect('.cartline .line-actions'),remove:rect('.cartline .line-actions button'),scrollWidth:document.documentElement.scrollWidth,width:innerWidth}}""")
  assert geom["scrollWidth"]==width,geom
  if desktop:
   assert geom["header"]["h"]==64 and geom["summary"]["h"]>=720 and abs(geom["summary"]["x"]-968)<2 and abs(geom["summary"]["y"]-160)<12,geom
   assert geom["summary"]["bg"]=="rgb(241, 236, 228)" and geom["cta"]["w"]==220 and geom["cta"]["h"]==48 and geom["cta"]["bg"]=="rgb(36, 33, 29)",geom
   assert geom["strip"]["h"]<=80,geom
   assert abs(geom["qty"]["x"]-geom["copy"]["x"])<1 and geom["qty"]["y"]>=geom["copy"]["y"]+geom["copy"]["h"],geom
   assert geom["remove"]["x"]>geom["copy"]["x"]+150 and geom["actions"]["x"]>geom["qty"]["x"]+geom["qty"]["w"],geom
   assert geom["qty"]["w"]<=78 and geom["qty"]["h"]==32,geom
  p.screenshot(path=screens/f"coupon-applied-{width}.png")
  (screens/f"geometry-{width}.json").write_text(json.dumps(geom,indent=2))
  # Real quantity repricing, never retain stale coupon amount.
  row=p.locator(".cartline").filter(has_text="Ghế băng Mộc")
  remove=row.get_by_role("button",name="Xóa Ghế băng Mộc",exact=True)
  save=row.get_by_role("button",name="Lưu để mua sau Ghế băng Mộc",exact=True)
  plus=row.get_by_role("button",name="Tăng số lượng",exact=True)
  expect(remove).to_be_visible();expect(save).to_be_visible()
  remove.focus();p.keyboard.press("Tab");expect(save).to_be_focused()
  p.keyboard.press("Tab");expect(plus).to_be_focused()
  p.keyboard.press("Space")
  expect(strip.get_by_role("status")).to_contain_text("567.000")
  expect(p.get_by_role("complementary").locator(".total dd" if desktop else ".compact-total")).to_contain_text("10.773.000")
  button(p,applied_remove).focus();p.keyboard.press("Enter")
  expect(strip).to_have_count(0)
  expect(coupon).to_be_focused()
  expect(p.get_by_role("complementary",name="Đơn hàng",exact=True).locator(".total dt")).to_have_text("Tổng tạm tính")
  expect(p.get_by_role("heading",name="Kiểm tra đơn hàng",level=1,exact=True)).to_be_visible()
  expect(p.get_by_role("complementary").get_by_text("11.340.000",exact=False).first).to_be_visible()
  expect(button(p,"Tiếp tục")).to_be_enabled()
  p.screenshot(path=screens/f"coupon-removed-{width}.png")
  coupon.fill("GRIP10");button(p,"Áp dụng").click()
  expect(strip.get_by_role("status")).to_contain_text("567.000")
  button(p,applied_continue).focus();p.keyboard.press("Enter")
  expect(p.get_by_role("heading",level=1,name="Thông tin người mua và giao hàng" if desktop else "Thông tin người mua")).to_be_visible()
  expect(strip).to_have_count(0)
  expect(p.get_by_role("complementary",name="Đơn hàng",exact=True)).to_be_visible()
  expect(p.get_by_role("complementary").locator(".total dd" if desktop else ".compact-total")).to_contain_text("10.773.000")
  assert p.evaluate("document.documentElement.scrollWidth<=innerWidth") and not errors,errors
  # Return to cart and exercise product removal using keyboard (no order).
  go(p,"cart")
  expect(strip.get_by_role("status")).to_contain_text("567.000")
  p.locator(".cartline").filter(has_text="Ghế băng Noma").get_by_role("button",name="Xóa Ghế băng Noma",exact=True).focus()
  p.keyboard.press("Enter")
  expect(p.locator(".cartline")).to_have_count(1)
  expect(strip.get_by_role("status")).to_contain_text("319.000")
  expect(p.get_by_role("complementary").locator(".total dd" if desktop else ".compact-total")).to_contain_text("6.061.000")
  print("PASS coupon applied/invalid/remove/reprice/next + keyboard controls",width,geom,flush=True)
  p.close()
 b.close()
