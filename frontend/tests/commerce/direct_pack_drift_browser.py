"""R10 actual direct Pack drift (label, composition, both), explicit same-SKU refresh."""
import os,sys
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
with sync_playwright() as p:
 staff=p.request.new_context(base_url=url)
 assert staff.post("/api/v1/admin/session",data={"token":os.environ["ADMIN_TOKEN"]}).status==204
 b=p.chromium.launch(executable_path=os.getenv("CHROMIUM") or None,headless=True,args=["--no-sandbox"])
 for width in (int(os.getenv("GRIP_TEST_WIDTH","390")),):
  for mode in ("label","quantity","combined"):
   pid,slug,name,variant,sku,refid=seed(staff)
   page=b.new_page(viewport={"width":width,"height":900});page.set_default_timeout(15000);errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
   add(page,slug,name);assert cart(page)[0]["packDetails"]["quantity"]==4;buyer(page);quote(page);prior=place(page,variant,sku,"Bộ 4 QA",4)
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
   print(f"PASS direct Pack {mode} {width}: stale preserved; explicit refresh exact SKU/qty; prior immutable; current order exact",flush=True)
   page.close()
   if label=="Bộ 4 QA":
    # Unique reference names per test cluster; release the synthetic fixture name
    # using the same ordinary staff edit, after historical assertions.
    ref=next(x for x in req(staff,"GET","/admin/references") if x["id"]==refid)
    req(staff,"PUT","/admin/references/"+refid,{k:ref[k] for k in ("kind","code","description","position","active","selling_unit","base_unit","revision","quantity")}|{"name":"Completed QA quantity fixture"})
 b.close()
