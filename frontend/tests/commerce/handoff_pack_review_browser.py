"""QB-PACK current composition drift/recovery/reconfirmation, actual local R9 API only."""
import os,sys,json
from pathlib import Path
from urllib.parse import urlsplit
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from qa5_pack_fixture import req,seed
from playwright.sync_api import sync_playwright,expect
url=(os.environ.get("GRIP_URL") or os.environ["QA_WEB_URL"]).rstrip("/")
assert urlsplit(url).hostname in ("127.0.0.1","localhost") and ("QA_WEB_URL" in os.environ or urlsplit(os.environ["DATABASE_URL"]).path.endswith("_test"))
screens=Path(os.environ.get("GRIP_SCREENSHOTS",os.getcwd()));screens.mkdir(parents=True,exist_ok=True)
PLACE_FAKE="--place-fake-cod" in sys.argv
if PLACE_FAKE:
 assert "QA_WEB_URL" in os.environ and urlsplit(url).hostname in ("127.0.0.1","localhost"),"Only isolated QA fake COD"
ACK="Tôi đã kiểm tra và chấp nhận các điều kiện hiện tại."
PAY="Tôi đồng ý với phương thức thanh toán và điều kiện đặt hàng đã hiển thị."
def button(page,name):return page.get_by_role("button",name=name,exact=True)
def buyer(page):
 page.get_by_label("Họ tên",exact=True).fill("QA Pack buyer")
 page.get_by_label("Số điện thoại",exact=True).fill("0900004321")
 page.get_by_label("Địa chỉ giao hàng",exact=True).fill("QA local address")
 page.get_by_label("Khu vực nhận hàng").select_option("HCM")
 page.get_by_label("Hình thức nhận hàng").select_option("hcm-delivery")
 page.get_by_label("Lịch khả dụng").select_option(index=1)
def to_review(page):
 page.get_by_role("checkbox",name=PAY,exact=True).check()
 button(page,"Xem lại đơn hàng").click()
 expect(page.get_by_role("heading",name="Kiểm tra và đặt hàng",exact=True)).to_be_visible()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv("CHROMIUM") or None,headless=True,args=["--no-sandbox"])
 staff=p.request.new_context(base_url=url);customer=p.request.new_context(base_url=url)
 staff_login={"email":os.environ["QA_STAFF_EMAIL"],"password":os.environ["QA_STAFF_PASSWORD"]} if "QA_WEB_URL" in os.environ else {"token":os.environ["ADMIN_TOKEN"]}
 assert staff.post("/api/v1/admin/session",data=staff_login).status==204
 login={"email":os.environ.get("GRIP_TEST_EMAIL") or os.environ["QA_CUSTOMER_EMAIL"],"password":os.environ.get("GRIP_TEST_PASSWORD") or os.environ["QA_CUSTOMER_PASSWORD"]}
 assert customer.post("/api/v1/auth/login",data=login).ok
 for width in (int(sys.argv[1] if len(sys.argv)>1 else os.environ.get("GRIP_TEST_WIDTH","390")),):
  pid,slug,name,variant,sku,packid=seed(staff)
  org=req(customer,"POST","/membership/businesses",{"name":"QA review "+str(width)})
  r=req(customer,"POST","/business/requests",{"business_id":org["id"],"request_type":"order_assistance","summary":"QA Pack change","requirements":"Synthetic review"})
  path="/business/requests/"+r["id"];admin="/admin"+path
  item={"product_id":pid,"variant_id":variant,"quantity":2}
  prop=req(staff,"POST",admin+"/proposal",{"summary":"QA fixed Pack","items":[item],"draft":True})["proposals"][0]
  req(staff,"POST",admin+"/proposal/"+prop["id"]+"/share")
  quote=req(staff,"POST",admin+"/quotation",{"proposal_id":prop["id"],"draft":True})["quotations"][0]
  issued=req(staff,"POST",admin+"/quotation/"+quote["id"]+"/issue")["quotations"][0]
  assert issued["total_vnd"]==240000 and issued["lines"][0]["pack_details"]["quantity"]==4
  req(customer,"POST",path+"/accept",{"quotation_id":quote["id"]})
  page=b.new_page(viewport={"width":width,"height":900});page.set_default_timeout(15000);errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
  page.goto(url+"/#/account/sign-in?returnTo=%2Fbusiness%2Frequest%2F"+r["id"])
  page.get_by_label("Email",exact=True).fill(login["email"]);page.get_by_label("Mật khẩu",exact=True).fill(login["password"]);button(page,"Đăng nhập").click()
  button(page,"Tiếp tục mua từ báo giá").click();expect(button(page,"Tiếp tục")).to_be_enabled()
  def cart_pack_qty():
   return page.evaluate("() => JSON.parse(localStorage.getItem('grip.commerce.v1')).cart[0].packDetails.quantity")
  assert cart_pack_qty()==4
  locked=page.locator("#handoff-lock-guidance")
  expect(locked).to_contain_text("Sản phẩm và số lượng theo báo giá đã chấp nhận.")
  expect(locked.get_by_role("link",name="quay về báo giá doanh nghiệp",exact=True)).to_be_visible()
  expect(page.get_by_text("Thay đổi hoặc xóa sản phẩm trước khi đặt hàng.",exact=True)).to_have_count(0)
  row=page.locator(".cartline")
  for label in ("Giảm số lượng","Tăng số lượng","Xóa "+name):
   expect(row.get_by_role("button",name=label,exact=True)).to_be_disabled()
  expect(row.get_by_role("group",name="Số lượng "+name)).to_have_attribute("aria-describedby","handoff-lock-guidance")
  page.screenshot(path=screens/f"pack-handoff-locked-{width}.png",full_page=True)
  expect(page.locator(".cartline").get_by_text("2 bộ × Bộ 4 QA",exact=True)).to_be_visible()
  button(page,"Tiếp tục").click();buyer(page)
  # Supplier updates actual canonical pack composition after handoff Cart;
  # quote must not silently accept a different master reference quantity.
  ref=next(x for x in req(staff,"GET","/admin/references") if x["id"]==packid)
  req(staff,"PUT","/admin/references/"+packid,{k:ref[k] for k in ("kind","code","name","description","position","active","selling_unit","base_unit","revision")}|{"quantity":5})
  button(page,"Tiếp tục thanh toán").click()
  expect(page.get_by_role("alert").filter(has_text="Quy cách hoặc số lượng bán hiện tại đã thay đổi")).to_be_visible()
  expect(page.get_by_role("heading",name="Thông tin người mua và giao hàng" if width==1440 else "Thông tin người mua",level=1,exact=True)).to_be_visible()
  page.screenshot(path=screens/f"pack-drift-blocked-{width}.png",full_page=True)
  page.get_by_role("link",name="Thay đổi · Quay về báo giá doanh nghiệp",exact=True).click()
  button(page,"Tiếp tục mua từ báo giá").click();expect(page.get_by_role("heading",name="Thay giỏ hàng hiện tại bằng sản phẩm trong báo giá?")).to_be_visible()
  button(page,"Xác nhận").click();expect(button(page,"Tiếp tục")).to_be_enabled()
  assert cart_pack_qty()==5
  assert req(customer,"GET",path)["quotations"][0]["lines"]==issued["lines"]
  button(page,"Tiếp tục").click();buyer(page)
  with page.expect_response(lambda x:x.url.endswith("/api/v1/checkout/quote") and x.request.method=="POST") as got:
   button(page,"Tiếp tục thanh toán").click()
  assert got.value.ok
  snap=got.value.json()["snapshot"];changes=snap["handoff"]["pack_revalidation"]
  assert changes[0]["reason"]=="changed" and changes[0]["quoted_pack_details"]["quantity"]==4 and changes[0]["current_pack_details"]["quantity"]==5
  to_review(page)
  expect(page.get_by_text("Bộ 4 QA · 1 bộ gồm 4 chiếc",exact=True)).to_be_visible()
  expect(page.get_by_text("Bộ 4 QA · 1 bộ gồm 5 chiếc",exact=True)).to_be_visible()
  consent=page.get_by_role("checkbox",name=ACK,exact=True)
  expect(consent).not_to_be_checked();expect(button(page,"Đặt hàng")).to_be_disabled()
  page.screenshot(path=screens/f"pack-revalidation-{width}.png",full_page=True)
  consent.check()
  # Navigation through Payment with the same reviewed quote does not revoke.
  page.get_by_role("link",name="Sửa phương thức thanh toán",exact=True).click();to_review(page);expect(consent).to_be_checked()
  # Changing delivery selection invalidates the current quote and its ack.
  page.get_by_role("link",name="Sửa thông tin giao nhận",exact=True).click()
  page.get_by_label("Lịch khả dụng").select_option(index=2)
  button(page,"Tiếp tục thanh toán").click();to_review(page)
  expect(consent).not_to_be_checked();expect(button(page,"Đặt hàng")).to_be_disabled()
  consent.check()
  if "QA_WEB_URL" not in os.environ or PLACE_FAKE:
   before_orders=len(req(customer,"GET","/orders"))
   with page.expect_response(lambda x:x.url.endswith("/api/v1/orders") and x.request.method=="POST") as placed:
    button(page,"Đặt hàng").click()
   assert placed.value.ok and placed.value.request.post_data_json["handoff_revalidation_accepted"] is True and placed.value.request.post_data_json["payment_method"]=="cod"
   order=placed.value.json();assert order["items"][0]["pack_details"]["quantity"]==5 and order["items"][0]["quantity"]==2
   h=order["checkout_snapshot"]["handoff"]
   assert h["revalidation_accepted"] is True and h["lines"]==issued["lines"] and order["total_vnd"]==320000
   expect(page.get_by_role("heading",name="Đặt hàng thành công")).to_be_visible()
   expect(page.get_by_text("2 bộ × Bộ 4 QA",exact=False).first).to_be_visible()
   actual_business=order["checkout_snapshot"]["business"]["business_name"]
   actual_quotation=h["quotation_ref"]
   assert actual_business==org["name"] and actual_quotation==quote["id"]
   assert len(req(customer,"GET","/orders"))==before_orders+1
   def receipt_context(w):
    page.set_viewport_size({"width":w,"height":620 if w==390 else 680})
    panel=page.get_by_role("region",name="Đặt hàng thành công",exact=True)
    expect(panel).to_be_visible()
    expect(panel.get_by_role("heading",name="Đặt hàng thành công",level=1,exact=True)).to_have_count(1)
    expect(page.locator("h1")).to_have_count(1)
    receipt=panel.get_by_role("region",name="Ngữ cảnh mua hàng đã xác nhận",exact=True)
    expect(receipt.get_by_text(actual_business,exact=True)).to_be_visible()
    expect(receipt.get_by_text(actual_quotation,exact=True)).to_be_visible()
    expect(panel.get_by_text(order["code"],exact=True)).to_be_visible()
    expect(panel.locator(".success-order-total dd")).to_contain_text("320.000")
    expect(panel.get_by_text("2 bộ × Bộ 4 QA",exact=False).first).to_be_visible()
    expect(panel.get_by_role("link",name="Xem đơn hàng",exact=True)).to_have_attribute("href","#/orders/"+order["id"])
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    geometry=page.evaluate("""()=>{const metrics=s=>{const e=document.querySelector(s),r=e.getBoundingClientRect(),c=getComputedStyle(e);return{x:r.x,y:r.y,w:r.width,h:r.height,bg:c.backgroundColor,color:c.color,border:c.borderTopColor}};return{width:innerWidth,height:innerHeight,panel:metrics('.business-success-panel'),heading:metrics('#checkout-business-success-title'),cta:metrics('.success-order-link'),context:metrics('.receipt-context'),scrollWidth:document.documentElement.scrollWidth,scrollHeight:document.documentElement.scrollHeight}}""")
    ref=geometry["panel"];cta=geometry["cta"]
    assert abs(ref["x"]-(24 if w==390 else 360))<1 and abs(ref["y"]-136)<1 and abs(ref["w"]-(342 if w==390 else 720))<1,geometry
    assert ref["h"]>=(428 if w==390 else 468) and ref["bg"]=="rgb(230, 239, 231)" and ref["border"]=="rgb(201, 220, 207)",geometry
    assert geometry["heading"]["color"]=="rgb(47, 107, 80)" and cta["bg"]=="rgb(36, 33, 29)" and cta["h"]==48,geometry
    assert abs(cta["w"]-(302 if w==390 else 260))<1 and cta["y"]+cta["h"]<=ref["y"]+ref["h"],geometry
    page.screenshot(path=screens/f"receipt-context-{w}-viewport.png")
    page.screenshot(path=screens/f"receipt-context-{w}-full.png",full_page=True)
    (screens/f"receipt-geometry-{w}.json").write_text(json.dumps(geometry,indent=2))
    print(f"PASS B2B receipt structural {w}x{geometry['height']}: panel {ref['w']}x{ref['h']} at ({ref['x']},{ref['y']}), CTA {cta['w']}x{cta['h']}",flush=True)
   receipt_context(width)
   if PLACE_FAKE:
    # One order only; inspect the SAME owner-scoped persisted receipt after
    # reload at the other width (lastReceipt in-memory cache is no longer used).
    other=1440 if width==390 else 390
    page.set_viewport_size({"width":other,"height":900})
    with page.expect_response(lambda x:x.url.endswith("/api/v1/orders/"+order["id"]) and x.request.method=="GET") as loaded:
     page.reload()
    assert loaded.value.ok
    persisted=loaded.value.json()
    assert persisted["checkout_snapshot"]["business"]["business_name"]==actual_business and persisted["checkout_snapshot"]["handoff"]["quotation_ref"]==actual_quotation
    receipt_context(other)
    assert len(req(customer,"GET","/orders"))==before_orders+1
    print("PASS one isolated fake COD order; actual persisted business/quotation visible at both 390 and 1440 after reload",flush=True)
   page.get_by_role("link",name="Xem đơn hàng").click()
   expect(page.get_by_text("2 bộ × Bộ 4 QA",exact=False).first).to_be_visible()
  else:
   expect(button(page,"Đặt hàng")).to_be_enabled()
   expect(page.get_by_text("2 bộ × Bộ 4 QA",exact=True).first).to_be_visible()
   assert req(customer,"GET",path)["quotations"][0]["lines"]==issued["lines"]
  assert not errors,errors
  assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
  page.screenshot(path=screens/f"pack-confirmed-order-{width}.png",full_page=True)
  print(f"PASS QB-PACK {width}px changed composition 4→5: stale cart blocked/recovered, old/current terms, ack preserved only same quote, new date requires reconfirm, no stale review, exact canonical qty2",flush=True)
  page.close()
 staff.dispose();customer.dispose();b.close()
