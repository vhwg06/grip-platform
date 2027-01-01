"""Regression for release-4 checkout failures; synthetic local live backend only."""
import os,uuid,re
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
url=os.environ["GRIP_URL"].rstrip("/")
assert url.startswith(("http://127.0.0.1:","http://localhost:"))
dir=Path(os.environ.get("GRIP_SCREENSHOTS","/tmp/grip-commerce-repair5"));dir.mkdir(parents=True,exist_ok=True)
def add(page,variant,qty=1):
 page.evaluate("""async ({variant,qty})=>{const {addToCart}=await import('/src/features/commerce/cart.ts');addToCart({id:'moc',variantId:variant,name:'Ghế băng Mộc',price:3190000,variant:variant==='natural'?'Natural':'Dark',quantity:qty})}""",{"variant":variant,"qty":qty})
def summary(page,stage):
 route={"cart":"/cart","buyer":"/checkout","payment":"/checkout/payment","review":"/checkout/review"}[stage]
 expect(page).to_have_url(url+"/#"+route)
 heading={"cart":"Kiểm tra đơn hàng","buyer":"Thông tin người mua" if page.viewport_size["width"]==390 else "Thông tin người mua và giao hàng","payment":"Thanh toán","review":"Kiểm tra và đặt hàng"}[stage]
 expect(page.get_by_role("heading",name=heading,level=1,exact=True)).to_be_visible()
 aside=page.get_by_role("complementary",name="Tổng đơn hàng" if stage=="review" else "Đơn hàng",exact=True)
 expect(aside).to_be_visible()
 details=aside.locator("#checkout-summary-details")
 if page.viewport_size["width"]==390 and stage!="review":
  toggle=aside.get_by_role("button",name="Xem chi tiết",exact=True)
  expect(toggle).to_have_attribute("aria-expanded","false")
  toggle.click()
  expect(aside.get_by_role("button",name="Thu gọn",exact=True)).to_have_attribute("aria-expanded","true")
 expect(details).to_be_visible()
 return aside
def row_amount(aside,label,text):
 dt=aside.locator("dl dt").filter(has_text=re.compile("^"+re.escape(label)+"$"))
 expect(dt).to_have_count(1)
 expect(dt.locator("xpath=following-sibling::dd")).to_contain_text(text)
def checkout_quote(page,button,expected_total):
 with page.expect_response(lambda r:r.url.endswith("/api/v1/checkout/quote") and r.request.method=="POST") as got:
  page.get_by_role("button",name=button,exact=True).click()
 assert got.value.ok
 data=got.value.json()["snapshot"]
 assert data["total_vnd"]==expected_total,data
 return got.value.request.post_data_json,data
def place(page,expected_total):
 with page.expect_response(lambda r:r.url.endswith("/api/v1/orders") and r.request.method=="POST") as got:
  page.get_by_role("button",name="Đặt hàng",exact=True).click()
 assert got.value.ok
 order=got.value.json()
 assert order["total_vnd"]==expected_total
 expect(page).to_have_url(url+"/#/checkout/success/"+order["id"])
 expect(page.get_by_role("heading",name="Đặt hàng thành công",level=1,exact=True)).to_be_visible()
 return order
def historical_summary(page,order,width):
 # Display exactly the captured commercial snapshot; styling cannot replace,
 # recalculate or omit zero discounts, delivery, assembly or payment rows.
 expect(page).to_have_url(url+"/#/orders/"+order["id"])
 aside=page.locator("aside.order-commercial-summary")
 expect(aside.get_by_role("heading",name="Tóm tắt đơn hàng",exact=True)).to_be_visible()
 snapshot=order["checkout_snapshot"];commercial=snapshot["commercial"]
 def cash(value,discount=False):return ("−" if discount else "")+f"{value:,}".replace(",",".")+" ₫"
 rows=[("Giá sản phẩm",cash(commercial["regular_merchandise_vnd"])),("Ưu đãi sản phẩm",cash(commercial["automatic_discount_vnd"],True))]
 if commercial.get("coupon",{}):rows.append(("Mã đã áp dụng",commercial["coupon"]["code"]))
 if commercial["coupon_discount_vnd"]>0:rows.append(("Giảm theo mã",cash(commercial["coupon_discount_vnd"],True)))
 rows.append(("Giao nhận",cash(commercial["shipping_vnd"])))
 if commercial["shipping_discount_vnd"]>0:rows.append(("Ưu đãi giao nhận",cash(commercial["shipping_discount_vnd"],True)))
 if snapshot["assembly_vnd"]:rows.append(("Lắp ráp",cash(snapshot["assembly_vnd"])))
 if snapshot.get("assembly_service"):rows.append(("Lịch lắp đặt khi đặt",snapshot["assembly_service"]["slot"]))
 for line in snapshot.get("assembly_lines") or []:rows.append((f"{line['name']} · {line['variant_label']} × {line['quantity']}",cash(line["total_vnd"])))
 if snapshot.get("business"):rows.append(("Doanh nghiệp khi đặt",snapshot["business"]["business_name"]))
 if snapshot.get("handoff"):rows.append(("Báo giá nguồn",snapshot["handoff"]["quotation_ref"]))
 rows.extend([("Tổng đơn hàng",cash(order["total_vnd"])),("Thanh toán","Khi nhận hàng")])
 actual=aside.locator("dl>div").evaluate_all("es=>es.map(e=>[e.querySelector('dt').innerText,e.querySelector('dd').innerText.replace(/\u00a0/g,' ')])")
 assert actual==[list(row) for row in rows],(actual,rows)
 expect(aside).to_have_css("background-color","rgb(241, 236, 228)")
 total=aside.locator(".summary-total")
 expect(total).to_have_css("border-top-width","1px")
 expect(total.locator("dd")).to_have_css("font-size","24px" if width==390 else "28px")
 expect(total.locator("dd")).to_have_css("font-weight","600")
 positives=sum(commercial[key]>0 for key in ("automatic_discount_vnd","coupon_discount_vnd","shipping_discount_vnd"))
 expect(aside.locator(".captured-discount")).to_have_count(positives)
 for row in aside.locator(".captured-discount dd").all():expect(row).to_have_css("color","rgb(47, 107, 80)")
 if commercial["automatic_discount_vnd"]==0:
  zero=aside.locator("dl>div").filter(has=page.get_by_text("Ưu đãi sản phẩm",exact=True))
  expect(zero).not_to_have_class(re.compile(r"captured-discount"))
  expect(zero.locator("dd")).to_have_css("color","rgb(36, 33, 29)")
 expect(aside.get_by_role("link",name="Hỗ trợ sau mua",exact=True)).to_have_attribute("href","#/aftersales/new/"+order["id"])
 assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
 page.screenshot(path=dir/f"historic-summary-{width}-{order['id']}.png",full_page=True)
def buyer(page,zone,service):
 page.get_by_label("Họ tên",exact=True).fill("QA Synthetic")
 page.get_by_label("Số điện thoại",exact=True).fill("0900000011")
 page.get_by_label("Khu vực nhận hàng").select_option(zone)
 page.get_by_label("Hình thức nhận hàng").select_option(service)
 page.get_by_label("Lịch khả dụng").select_option(index=1)
with sync_playwright() as p:
 staff=p.request.new_context(base_url=url)
 assert staff.post('/api/v1/admin/session',data={"token":os.environ["ADMIN_TOKEN"]}).status==204
 code='QA'+uuid.uuid4().hex[:8].upper()
 resp=staff.post('/api/v1/admin/promotions',data={"name":"QA cart refresh","kind":"coupon","code":code,"effect":"percent","value":10,"apply_to":"all"})
 assert resp.ok,resp.status
 assert staff.post('/api/v1/admin/promotions/'+resp.json()['id']+'/activate').ok
 staff.dispose()
 browser=p.chromium.launch(executable_path=os.getenv("CHROMIUM","/usr/bin/chromium"),headless=True,args=["--no-sandbox"])
 for width in (1440,390):
  page=browser.new_page(viewport={"width":width,"height":900});errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
  page.goto(url+"/#/cart");add(page,"natural");add(page,"dark")
  cart=summary(page,"cart")
  row_amount(cart,"Tạm tính","6.380.000")
  row_amount(cart,"Tổng tạm tính","6.380.000")
  coupon=page.locator("details.coupon")
  coupon.locator("summary").filter(has_text="Thêm mã").click()
  coupon.get_by_role("textbox",name="Mã khuyến mãi",exact=True).fill(code)
  coupon.get_by_role("button",name="Áp dụng",exact=True).click()
  row_amount(cart,"Mã khuyến mãi","638.000")
  expect(page.locator(".coupon-resolved").get_by_role("status")).to_contain_text(code)
  add(page,"natural")
  page.goto(url+"/#/checkout")
  buyer_summary=summary(page,"buyer")
  row_amount(buyer_summary,"Tạm tính","9.570.000")
  row_amount(buyer_summary,"Giảm giá","957.000")
  expect(buyer_summary.locator('dl').get_by_text("638.000",exact=False)).to_have_count(0)
  expect(buyer_summary.get_by_text("3 sản phẩm")).to_be_visible()
  page.screenshot(path=dir/f"stale-requote-{width}.png",full_page=True)
  buyer(page,"HCM","hcm-delivery")
  page.get_by_label("Địa chỉ giao hàng",exact=True).fill("QA local delivery address")
  page.get_by_role("checkbox",name="Lắp đặt Ghế băng Mộc · Natural",exact=True).check()
  page.get_by_label("Số lượng lắp đặt · Ghế băng Mộc · Natural").select_option("1")
  page.get_by_role("checkbox",name="Tôi đồng ý phí và lịch lắp đặt đã chọn.").check()
  page.screenshot(path=dir/f"assembly-line-{width}.png",full_page=True)
  request,snapshot=checkout_quote(page,"Tiếp tục thanh toán",8843000)
  assert sorted((i["variant_id"],i["quantity"]) for i in request["items"])==[("dark",1),("natural",2)] and request["coupon_code"]==code
  assert request["assembly_consent"] is True and request["assembly_lines"]==[{"product_id":"moc","variant_id":"natural","quantity":1}]
  assert snapshot["assembly_vnd"]==150000 and snapshot["commercial"]["regular_merchandise_vnd"]==9570000 and snapshot["commercial"]["coupon_discount_vnd"]==957000
  payment=summary(page,"payment")
  row_amount(payment,"Tổng hiện tại","8.843.000")
  row_amount(payment,"Giao/nhận hàng","80.000");row_amount(payment,"Lắp đặt","150.000")
  expect(payment.get_by_text("Tính sau khi chọn dịch vụ")).to_have_count(0)
  page.screenshot(path=dir/f"payment-fees-{width}.png",full_page=True)
  page.get_by_role("checkbox",name="Tôi đồng ý với phương thức thanh toán và điều kiện đặt hàng đã hiển thị.",exact=True).check()
  page.get_by_role("button",name="Xem lại đơn hàng").click()
  row_amount(summary(page,"review"),"Tổng thanh toán","8.843.000")
  expect(page.get_by_text("Lắp đặt theo sản phẩm",exact=True)).to_be_visible()
  delivery_order=place(page,8843000)
  assert sorted((i["variant_id"],i["quantity"]) for i in delivery_order["items"])==[("dark",1),("natural",2)]
  assert delivery_order["checkout_snapshot"]["assembly_lines"][0]["variant_id"]=="natural"
  assert delivery_order["checkout_snapshot"]["assembly_lines"][0]["quantity"]==1
  detail_writes=[]
  def read_only(r):
   if r.method in ("POST","PUT","PATCH","DELETE") and "/api/v1/" in r.url:detail_writes.append(r.url)
  page.on("request",read_only)
  with page.expect_response(lambda r:r.request.method=="GET" and r.url.endswith("/api/v1/orders/"+delivery_order["id"])) as delivered_detail:
   page.get_by_role("link",name="Xem chi tiết đơn hàng",exact=True).click()
  assert delivered_detail.value.ok
  actual=delivered_detail.value.json()
  assert actual["checkout_snapshot"]==delivery_order["checkout_snapshot"] and actual["total_vnd"]==delivery_order["total_vnd"]
  historical_summary(page,delivery_order,width)
  assert not detail_writes
  page.remove_listener("request",read_only)
  page.goto(url+"/#/cart");add(page,"natural")
  page.get_by_role("button",name="Tiếp tục",exact=True).click()
  buyer(page,"HN","hn-pickup")
  expect(page.get_by_label("Địa chỉ giao hàng",exact=True)).to_have_count(0)
  page.get_by_label("Người nhận thay (nếu có)").fill("QA Alternate")
  page.screenshot(path=dir/f"pickup-buyer-{width}.png",full_page=True)
  with page.expect_response(lambda r:r.url.endswith("/api/v1/checkout/quote") and r.request.method=="POST") as pickup_quote:
   page.get_by_role("button",name="Tiếp tục thanh toán").click()
  assert pickup_quote.value.ok
  pickup=pickup_quote.value.json()["snapshot"]
  assert pickup["assembly_vnd"]==0 and pickup_quote.value.request.post_data_json["alternate_collector"]=="QA Alternate"
  page.get_by_role("checkbox",name="Tôi đồng ý với phương thức thanh toán và điều kiện đặt hàng đã hiển thị.",exact=True).check();page.get_by_role("button",name="Xem lại đơn hàng").click()
  expect(page.get_by_text("Người nhận thay: QA Alternate",exact=True)).to_be_visible()
  expect(page.get_by_text("Nhận tại:",exact=False).first).to_be_visible()
  page.screenshot(path=dir/f"pickup-review-{width}.png",full_page=True)
  pickup_order=place(page,pickup["total_vnd"])
  assert pickup_order["id"]!=delivery_order["id"]
  link=page.get_by_role("link",name="Xem chi tiết đơn hàng",exact=True)
  expect(link).to_have_attribute("href","#/orders/"+pickup_order["id"])
  detail_writes.clear();page.on("request",read_only)
  with page.expect_response(lambda r:r.request.method=="GET" and r.url.endswith("/api/v1/orders/"+pickup_order["id"])) as pickup_detail:
   link.click()
  assert pickup_detail.value.ok
  actual=pickup_detail.value.json()
  assert actual["checkout_snapshot"]==pickup_order["checkout_snapshot"] and actual["total_vnd"]==pickup_order["total_vnd"]
  expect(page.get_by_role("heading",name="Thông tin nhận tại điểm")).to_be_visible()
  expect(page.get_by_text("Người nhận thay: QA Alternate")).to_be_visible()
  historical_summary(page,pickup_order,width)
  assert not detail_writes
  page.remove_listener("request",read_only)
  assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
  assert not errors,errors
  page.screenshot(path=dir/f"pickup-order-{width}.png",full_page=True)
  print(f"PASS {width}px current cart re-quote, per-variant selection, payment/review fees, pickup without address + alternate collector",flush=True)
  page.close()
 browser.close()
