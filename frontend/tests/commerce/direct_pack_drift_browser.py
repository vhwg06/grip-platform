"""R10 actual direct Pack drift (label, composition, both), explicit same-SKU refresh."""
import os,sys,json
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from qa5_pack_fixture import req,seed
from playwright.sync_api import sync_playwright,expect
url=os.environ["GRIP_URL"].rstrip("/")
assert urlsplit(url).hostname in ("127.0.0.1","localhost") and urlsplit(os.environ["DATABASE_URL"]).path.endswith("_test")
screens=Path(os.environ.get("GRIP_SCREENSHOTS","/tmp/grip-r10-direct"));screens.mkdir(parents=True,exist_ok=True)
PAY="Tôi đồng ý với phương thức thanh toán và điều kiện đặt hàng đã hiển thị."
def button(page,name):return page.get_by_role("button",name=name,exact=True)
def add(page,slug,name):
 page.goto(url+"/#/products/"+slug)
 expect(page.get_by_role("heading",name=name,level=1)).to_be_visible()
 page.locator("#purchase-quantity").fill("2")
 button(page,"Thêm vào giỏ").click()
 page.locator("header a.cart").click()
 expect(button(page,"Tiếp tục")).to_be_enabled()
def cart(page):return page.evaluate("JSON.parse(localStorage.getItem('grip.commerce.v1')).cart")
def buyer(page):
 button(page,"Tiếp tục").click()
 page.get_by_label("Họ tên",exact=True).fill("QA Pack buyer")
 page.get_by_label("Số điện thoại",exact=True).fill("0900004321")
 page.get_by_label("Địa chỉ giao hàng",exact=True).fill("QA local address")
 page.get_by_label("Khu vực nhận hàng").select_option("HCM")
 page.get_by_label("Hình thức nhận hàng").select_option("hcm-delivery")
 page.get_by_label("Lịch khả dụng").select_option(index=1)
def quote(page):
 with page.expect_response(lambda x:x.url.endswith("/api/v1/checkout/quote") and x.request.method=="POST") as got:
  button(page,"Tiếp tục thanh toán").click()
 assert got.value.ok,got.value.text()
 return got.value.json()["snapshot"]
def place(page,variant,sku,label,qty):
 page.get_by_role("checkbox",name=PAY,exact=True).check()
 button(page,"Xem lại đơn hàng").click()
 expect(page.get_by_role("heading",name="Kiểm tra và đặt hàng",exact=True)).to_be_visible()
 expect(page.get_by_role("complementary").get_by_text("2 bộ × "+label,exact=True)).to_be_visible()
 with page.expect_response(lambda x:x.url.endswith("/api/v1/orders") and x.request.method=="POST") as got:
  button(page,"Đặt hàng").click()
 assert got.value.ok,got.value.text()
 order=got.value.json(); l=order["items"][0];assert (l["variant_id"],l["sku"],l["quantity"],l["pack"],l["pack_details"]["quantity"],order["total_vnd"])==(variant,sku,2,label,qty,320000),order
 receipt=page.locator("section.personal-success-panel")
 expect(page).to_have_url(url+"/#/checkout/success/"+order["id"])
 expect(receipt.get_by_role("heading",level=1,name="Đặt hàng thành công",exact=True)).to_be_visible()
 expect(receipt.get_by_role("link",name="Xem chi tiết đơn hàng",exact=True)).to_have_attribute("href","#/orders/"+order["id"])
 packs=receipt.get_by_role("region",name="Quy cách sản phẩm đã đặt",exact=True)
 expect(packs.get_by_role("listitem").filter(has_text="1 bộ gồm "+str(qty)+" chiếc")).to_be_visible()
 return order
def receipt_document(page,order):
 path="/api/v1/orders/"+order["id"]+"/receipt"
 response=page.request.get(url+path)
 assert response.status==200,"historical receipt GET HTTP "+str(response.status)
 doc=response.json()
 assert set(doc)=={"kind","reference","issued_at","currency","items","total_vnd","snapshot","note"}
 assert doc["kind"]=="order_confirmation" and doc["reference"]==order["code"] and doc["currency"]=="VND"
 assert datetime.fromisoformat(doc["issued_at"].replace("Z","+00:00"))==datetime.fromisoformat(order["created_at"].replace("Z","+00:00"))
 assert doc["items"]==order["items"] and doc["total_vnd"]==order["total_vnd"] and doc["snapshot"]==order["checkout_snapshot"]
 assert isinstance(doc["note"],str) and "không phải hóa đơn thuế" in doc["note"]
 return doc
def change_current_catalog(staff,page,pid,slug,name,variant,sku,label,qty):
 root="/admin/products/"+pid
 typed=req(staff,"GET",root+"/typed-variants")
 before=next(v for v in typed["variants"] if v["variant_id"]==variant)
 assert before["price_vnd"]==120000 and before["active"] and before["sku"]==sku
 # A price-only command uses the actual current revision, never rewrites stock.
 req(staff,"PUT",root+"/typed-variants/"+variant,{"revision":typed["revision"],"price_vnd":150000})
 fresh=next(x for x in req(staff,"GET","/admin/products") if x["id"]==pid)
 assert fresh["name"]==name and fresh["slug"]==slug and fresh["default_variant_id"]==variant
 new_name=name+" QA giá hiện tại"
 payload={k:fresh[k] for k in ("id","name","slug","category","description","price_vnd","stock","image","revision","default_variant_id")}
 payload.update(name=new_name,preserve_variants=True,status="published",variants=[])
 req(staff,"PUT",root,payload)
 current=next(v for v in req(staff,"GET",root+"/typed-variants")["variants"] if v["variant_id"]==variant)
 assert (current["sku"],current["active"],current["stock"],current["pack"],current["pack_details"])==(before["sku"],before["active"],before["stock"],before["pack"],before["pack_details"])
 assert current["price_vnd"]==150000
 # Public Catalog genuinely differs from the historical purchase now.
 public=page.request.get(url+"/api/v1/catalog/products/"+slug)
 assert public.status==200,"current public catalog GET HTTP "+str(public.status)
 public=public.json()
 assert public["model"]["id"]==pid and public["model"]["name"]==new_name and public["model"]["price_vnd"]==150000
 variant_data=next(v for v in public["variants"] if v["id"]==variant)
 assert variant_data["sku"]==sku and variant_data["price_vnd"]==150000 and variant_data["pack"]==label and variant_data["pack_details"]["quantity"]==qty
 return new_name
def assert_historical_download(page,prior,before_doc,new_name):
 path="/api/v1/orders/"+prior["id"]+"/receipt"
 page.goto(url+"/#/orders/"+prior["id"])
 expect(page.get_by_role("heading",name=prior["code"],level=1,exact=True)).to_be_visible()
 history=page.locator(".historyline")
 expect(history).to_have_count(1)
 line=prior["items"][0]
 expect(history.get_by_text(line["name"],exact=True)).to_be_visible()
 expect(history).to_contain_text("120.000")
 expect(history).to_contain_text("2 bộ × Bộ 4 QA")
 expect(history).to_contain_text("1 bộ gồm 4 chiếc")
 expect(history).not_to_contain_text(new_name)
 expect(history).not_to_contain_text("150.000")
 # Real customer action, not generated test data: observe receipt API and
 # Chromium download, parse the actual file in memory (no exported artifact).
 download_button=page.get_by_role("button",name="Tải xác nhận đơn hàng (.json)",exact=True)
 expect(download_button).to_be_enabled()
 with page.expect_response(lambda r:urlsplit(r.url).path==path and r.request.method=="GET") as response:
  with page.expect_download() as downloaded:
   download_button.click()
 assert response.value.status==200 and response.value.json()==before_doc
 d=downloaded.value
 assert d.failure() is None and d.suggested_filename=="xac-nhan-"+prior["code"]+".json"
 with Path(d.path()).open("rb") as f:raw=f.read(65537)
 assert 0<len(raw)<=65536,"historical receipt download exceeds fixture bound"
 doc=json.loads(raw)
 assert doc==before_doc
 assert doc["items"]==prior["items"] and doc["snapshot"]==prior["checkout_snapshot"] and doc["total_vnd"]==320000
 assert doc["items"][0]["name"]==line["name"] and doc["items"][0]["unit_price_vnd"]==120000
 assert doc["items"][0]["pack"]=="Bộ 4 QA" and doc["items"][0]["pack_details"]["quantity"]==4
 assert receipt_document(page,prior)==before_doc
 persisted=page.request.get(url+"/api/v1/orders/"+prior["id"])
 assert persisted.status==200
 persisted=persisted.json()
 assert persisted["items"]==prior["items"] and persisted["total_vnd"]==prior["total_vnd"] and persisted["checkout_snapshot"]==prior["checkout_snapshot"]

with sync_playwright() as p:
 staff=p.request.new_context(base_url=url)
 assert staff.post("/api/v1/admin/session",data={"token":os.environ["ADMIN_TOKEN"]}).status==204
 b=p.chromium.launch(executable_path=os.getenv("CHROMIUM") or None,headless=True,args=["--no-sandbox"])
 for width in (int(os.getenv("GRIP_TEST_WIDTH","390")),):
  for mode in ("label","quantity","combined"):
   pid,slug,name,variant,sku,refid=seed(staff)
   page=b.new_page(viewport={"width":width,"height":900});page.set_default_timeout(15000);errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
   add(page,slug,name);assert cart(page)[0]["packDetails"]["quantity"]==4;buyer(page);quote(page);prior=place(page,variant,sku,"Bộ 4 QA",4)
   if mode=="combined":
    assert prior["items"][0]["name"]==name and prior["items"][0]["unit_price_vnd"]==120000
    before_doc=receipt_document(page,prior)
   add(page,slug,name);old=cart(page);assert old[0]["packDetails"]["reference_id"]==refid
   label=("Pack đã đổi "+mode) if mode!="quantity" else "Bộ 4 QA";qty=5 if mode!="label" else 4
   ref=next(x for x in req(staff,"GET","/admin/references") if x["id"]==refid)
   req(staff,"PUT","/admin/references/"+refid,{k:ref[k] for k in ("kind","code","description","position","active","selling_unit","base_unit","revision")}|{"name":label,"quantity":qty})
   buyer(page);q=quote(page);assert q["lines"][0]["pack"]==label and q["lines"][0]["pack_details"]["quantity"]==qty
   expect(page.get_by_role("heading",name="Kiểm tra quy cách hiện tại")).to_be_visible()
   assert cart(page)==old
   expect(page.get_by_role("button",name="Xác nhận cập nhật quy cách")).to_be_visible()
   page.screenshot(path=screens/f"stale-{mode}-{width}.png",full_page=True)
   button(page,"Xác nhận cập nhật quy cách").click()
   now=cart(page);assert len(now)==1 and now[0]["variantId"]==variant and now[0]["quantity"]==2 and now[0]["pack"]==label and now[0]["packDetails"]["quantity"]==qty
   q=quote(page);assert q["lines"][0]["sku"]==sku
   order=place(page,variant,sku,label,qty)
   historical=page.evaluate("async id=>await fetch('/api/v1/orders/'+id).then(r=>r.json())",prior["id"])
   assert historical["items"]==prior["items"]
   assert not errors,errors
   page.screenshot(path=screens/f"receipt-{mode}-{width}.png",full_page=True)
   if mode=="combined":
    all_before=page.request.get(url+"/api/v1/orders")
    assert all_before.status==200
    all_before=all_before.json()
    assert len(all_before)==2 and {o["id"] for o in all_before}=={prior["id"],order["id"]}
    customer_writes=[]
    def observe_customer(request):
     if urlsplit(request.url).path.startswith("/api/v1/") and request.method not in ("GET","HEAD","OPTIONS"):
      customer_writes.append(request.method)
    page.on("request",observe_customer)
    new_name=change_current_catalog(staff,page,pid,slug,name,variant,sku,label,qty)
    assert_historical_download(page,prior,before_doc,new_name)
    all_after=page.request.get(url+"/api/v1/orders")
    assert all_after.status==200 and all_after.json()==all_before
    assert not customer_writes and not errors
    page.remove_listener("request",observe_customer)
    print(f"PASS ORD-DOC-002 {width}: actual Catalog title/price and Pack changed; prior order UI and genuine JSON download retain exact purchase document; no customer writes",flush=True)
   print(f"PASS direct Pack {mode} {width}: stale preserved; explicit refresh exact SKU/qty; prior immutable; current order exact",flush=True)
   page.close()
   if label=="Bộ 4 QA":
    # Unique reference names per test cluster; release the synthetic fixture name
    # using the same ordinary staff edit, after historical assertions.
    ref=next(x for x in req(staff,"GET","/admin/references") if x["id"]==refid)
    req(staff,"PUT","/admin/references/"+refid,{k:ref[k] for k in ("kind","code","description","position","active","selling_unit","base_unit","revision","quantity")}|{"name":"Completed QA quantity fixture"})
 b.close()
