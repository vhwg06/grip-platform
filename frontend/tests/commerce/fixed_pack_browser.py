"""SF06: fixed Pack MasterReference through PDP→Cart→Checkout→historical Order.
Staff fixture uses normal public admin APIs, never SQL or existing data.
"""
import os,uuid
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
url=os.environ["GRIP_URL"].rstrip("/")
assert url.startswith(("http://127.0.0.1:","http://localhost:"))
screens=Path(os.environ.get("GRIP_SCREENSHOTS","/tmp/grip-qa4-pack"));screens.mkdir(parents=True,exist_ok=True)
def req(c,m,path,data=None):
 r=c.fetch("/api/v1"+path,method=m,data=data)
 assert r.ok,(m,path,r.status,r.text()[:500])
 return r.json() if r.status!=204 else None
def seed(staff):
 suffix=uuid.uuid4().hex[:6]
 packdef=req(staff,"POST","/admin/references",{"kind":"definition","code":"qa-pack-"+suffix,"name":"Quy cách QA","value_kind":"master_reference","target_kind":"pack"})
 pack=req(staff,"POST","/admin/references",{"kind":"pack","code":"qa-four-"+suffix,"name":"Bộ 4 QA","quantity":4,"selling_unit":"bộ","base_unit":"chiếc"})
 finish=req(staff,"POST","/admin/references",{"kind":"definition","code":"qa-finish-"+suffix,"name":"Hoàn thiện QA","value_kind":"enum"})
 red=req(staff,"POST","/admin/references",{"kind":"option","code":"qa-red-"+suffix,"name":"Red","parent_id":finish["id"]})
 pid="qa-fixed-pack-"+suffix;name="Ghế QA bộ cố định "+suffix
 model=req(staff,"POST","/admin/products",{"id":pid,"name":name,"category":"Ghế băng","description":"Synthetic fixed pack fixture","price_vnd":0,"stock":0,"status":"draft","image":"/assets/storefront/21a9cbcb40e42432.webp","variants":[]})
 root="/admin/products/"+pid
 req(staff,"PUT",root+"/fixed-values/"+packdef["id"],{"value":pack["id"],"revision":model["revision"]})
 revision=req(staff,"GET",root+"/dimensions")["revision"]
 revision=req(staff,"PUT",root+"/dimensions",{"revision":revision,"dimensions":[{"definition_id":finish["id"],"role":"finish","values":[red["id"]]}]})["revision"]
 sku="QA-PACK-"+suffix.upper()
 made=req(staff,"POST",root+"/variants/create",{"revision":revision,"selection":{finish["id"]:red["id"]},"sku":sku})
 variant=made["variant_id"];revision=made["revision"]
 req(staff,"PUT",root+"/typed-variants/"+variant,{"revision":revision,"price_vnd":120000,"stock":8,"active":True,"default_variant_id":variant})
 gallery=req(staff,"GET",root+"/gallery")
 req(staff,"PUT",root+"/gallery",{"revision":gallery["revision"],"media":[{"id":"qa-pack-main","path":"/assets/storefront/21a9cbcb40e42432.webp","alt":"QA pack","primary_image":True}]})
 fresh=next(x for x in req(staff,"GET","/admin/products") if x["id"]==pid)
 req(staff,"PUT",root,{**{k:fresh[k] for k in ("id","name","slug","category","description","price_vnd","stock","image","revision","default_variant_id")},"preserve_variants":True,"status":"published","variants":[]})
 return pid,fresh["slug"],name,variant,sku
with sync_playwright() as p:
 staff=p.request.new_context(base_url=url)
 assert staff.post("/api/v1/admin/session",data={"token":os.environ["ADMIN_TOKEN"]}).status==204
 pid,slug,name,variant,sku=seed(staff)
 staff.dispose()
 guest=p.request.new_context(base_url=url)
 product=req(guest,"GET","/catalog/products/"+slug)
 v=next(x for x in product["variants"] if x["id"]==variant)
 assert v["pack"]=="Bộ 4 QA",v
 assert v["sku"]==sku.lower(),v
 sku=v["sku"]
 assert all(d["role"]!="pack" for d in product["typed_dimensions"]),product["typed_dimensions"]
 guest.dispose()
 b=p.chromium.launch(executable_path=os.getenv("CHROMIUM") or None,headless=True,args=["--no-sandbox"])
 for width in (390,1440):
  page=b.new_page(viewport={"width":width,"height":900});errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
  page.goto(url+"/#/products/"+slug)
  expect(page.get_by_role("heading",name=name,level=1)).to_be_visible()
  page.locator("#purchase-quantity").fill("2")
  expect(page.get_by_text("2 bộ × Bộ 4 QA",exact=False)).to_be_visible()
  page.get_by_role("button",name="Thêm vào giỏ",exact=True).click();page.locator("header a.cart").click()
  expect(page.get_by_role("button",name="Tiếp tục đặt hàng")).to_be_enabled()
  cart_line=page.locator(".cartline").filter(has_text=name)
  expect(cart_line.get_by_text("Red",exact=True)).to_be_visible()
  expect(cart_line.get_by_text("2 bộ × Bộ 4 QA",exact=True)).to_be_visible()
  expect(cart_line.get_by_text("240.000",exact=False)).to_be_visible()
  assert page.evaluate("() => {const a=JSON.parse(localStorage.getItem('grip.commerce.v1')).cart;return a.length===1 && a[0].quantity===2 && a[0].pack==='Bộ 4 QA'}")
  page.screenshot(path=screens/f"pack-cart-{width}.png",full_page=True)
  page.get_by_role("button",name="Tiếp tục đặt hàng").click()
  summary=page.get_by_role("complementary",name="Tóm tắt đơn hàng")
  expect(summary.get_by_text("2 bộ × Bộ 4 QA",exact=True)).to_be_visible()
  expect(summary.get_by_text("240.000",exact=False).first).to_be_visible()
  page.get_by_label("Họ tên",exact=True).fill("QA Pack")
  page.get_by_label("Số điện thoại",exact=True).fill("0900004321")
  page.get_by_label("Địa chỉ giao hàng",exact=True).fill("QA local address")
  page.get_by_label("Khu vực nhận hàng").select_option("HCM")
  page.get_by_label("Hình thức nhận hàng").select_option("hcm-delivery")
  page.get_by_label("Lịch khả dụng").select_option(index=1)
  with page.expect_response(lambda r:r.url.endswith("/api/v1/checkout/quote") and r.request.method=="POST") as quoted:
   page.get_by_role("button",name="Tiếp tục thanh toán").click()
  assert quoted.value.ok
  q=quoted.value.json()["snapshot"];line=q["lines"][0]
  assert line["variant_id"]==variant and line["sku"]==sku and line["pack"]=="Bộ 4 QA",(line,variant,sku)
  assert line["quantity"]==2 and line["unit_price_vnd"]==120000
  assert q["commercial"]["regular_merchandise_vnd"]==240000 and q["total_vnd"]==320000
  expect(summary.get_by_text("2 bộ × Bộ 4 QA",exact=True)).to_be_visible()
  expect(summary.get_by_text("320.000",exact=False).first).to_be_visible()
  page.get_by_role("checkbox",name="Tôi đồng ý với phương thức thanh toán và điều kiện đặt hàng đã hiển thị.").check()
  page.get_by_role("button",name="Kiểm tra đơn hàng").click()
  expect(summary.get_by_text("2 bộ × Bộ 4 QA",exact=True)).to_be_visible()
  expect(summary.get_by_text("320.000",exact=False).first).to_be_visible()
  page.screenshot(path=screens/f"pack-review-{width}.png",full_page=True)
  page.get_by_role("button",name="Xác nhận đặt hàng").click()
  expect(page.get_by_role("heading",name="Đã đặt hàng thành công")).to_be_visible()
  expect(page.get_by_text("2 bộ × Bộ 4 QA",exact=False)).to_be_visible()
  oid=page.url.split("/")[-1]
  order=page.evaluate("async id=>await fetch('/api/v1/orders/'+id).then(r=>r.json())",oid)
  line=order["items"][0]
  assert (line["variant_id"],line["sku"],line["pack"],line["quantity"],line["unit_price_vnd"])==(variant,sku,"Bộ 4 QA",2,120000)
  assert order["checkout_snapshot"]["lines"][0]["pack"]=="Bộ 4 QA" and order["total_vnd"]==320000
  page.get_by_role("link",name="Xem chi tiết đơn hàng").click()
  expect(page.get_by_text("2 bộ × Bộ 4 QA",exact=False).first).to_be_visible()
  assert not errors,errors
  assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
  page.screenshot(path=screens/f"pack-order-{width}.png",full_page=True)
  print(f"PASS SF06 {width}px fixed pack Red, qty2 packs ×120k, authoritative quote/order pack snapshot, visible cart/payment/review/receipt",flush=True)
  page.close()
 b.close()
