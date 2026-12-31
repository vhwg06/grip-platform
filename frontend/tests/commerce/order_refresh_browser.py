"""R6-API-01 real disposable API/DB browser test: rejected stale reschedule
reconciles order header/action eligibility and groups, incl partial refresh outage.
"""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
url=os.environ["GRIP_URL"].rstrip("/")
assert url.startswith(("http://127.0.0.1:","http://localhost:"))
screens=Path(os.environ.get("GRIP_SCREENSHOTS","/tmp/grip-qa3-order-refresh"));screens.mkdir(parents=True,exist_ok=True)
def place(page):
 return page.evaluate("""async()=>{
 const options=await fetch('/api/v1/checkout/options?zone=HCM').then(r=>r.json());
 const o=options.options.find(o=>o.id==='hcm-delivery');
 const items=[{product_id:'moc',variant_id:'natural',quantity:1}];
 const quote=await fetch('/api/v1/checkout/quote',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({items,zone:'HCM',option_id:o.id,slot:o.slots[0]})}).then(r=>r.json());
 const r=await fetch('/api/v1/orders',{method:'POST',headers:{'Content-Type':'application/json','Idempotency-Key':crypto.randomUUID()},body:JSON.stringify({items,quote_id:quote.id,customer_name:'QA refresh',phone:'0900004321',delivery_address:'QA local address',payment_method:'cod'})});
 if(!r.ok)throw Error(await r.text());return r.json()
 }""")
def header(page):return page.locator(".panel").filter(has=page.get_by_role("heading",name="Trạng thái đơn hàng",exact=True)).first
def update_staff(staff,oid,g,state):
 r=staff.post(f"/api/v1/admin/orders/{oid}/fulfillments/{g['id']}/transition",data={"status":state,"version":g["version"]})
 assert r.ok,r.status
 return next(x for x in r.json()["groups"] if x["id"]==g["id"])
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv("CHROMIUM") or None,headless=True,args=["--no-sandbox"])
 staff=p.request.new_context(base_url=url)
 assert staff.post("/api/v1/admin/session",data={"token":os.environ["ADMIN_TOKEN"]}).status==204
 for width in (390,1440):
  for mode in ("normal","refresh-outage"):
   page=b.new_page(viewport={"width":width,"height":900});errors=[];reads=[];page.on("pageerror",lambda e:errors.append(str(e)));page.on("request",lambda r:reads.append(r.url) if r.method=="GET" else None)
   page.goto(url+"/#/orders");order=place(page);oid=order["id"]
   page.goto(url+"/#/orders/"+oid)
   expect(header(page).get_by_text("Chờ xác nhận",exact=True)).to_be_visible()
   expect(page.get_by_role("link",name="Hủy đơn hàng",exact=True)).to_be_visible()
   read_count=lambda:sum(x.endswith("/api/v1/orders/"+oid) or x.endswith("/api/v1/orders/"+oid+"/fulfillment") for x in reads)
   initial_reads=read_count();assert initial_reads<=3,initial_reads
   page.wait_for_timeout(350);assert read_count()==initial_reads,"Unexpected recursive initial refresh"
   page.get_by_role("button",name="Đổi lịch giao nhận",exact=True).click()
   page.get_by_role("region",name="Đổi lịch giao nhận").get_by_role("radio").first.check()
   group=staff.get(f"/api/v1/admin/orders/{oid}/fulfillment").json()["groups"][0];original=group["slot"]
   assert staff.patch(f"/api/v1/admin/orders/{oid}",data={"status":"confirmed"}).ok
   # Parent status and group have both changed since the customer loaded detail.
   group=next(x for x in staff.get(f"/api/v1/admin/orders/{oid}/fulfillment").json()["groups"] if x["id"]==group["id"])
   group=update_staff(staff,oid,group,"in_transit")
   route="**/api/v1/orders/"+oid
   if mode=="refresh-outage":page.route(route,lambda r:r.abort("failed") if r.request.method=="GET" else r.continue_())
   with page.expect_response(lambda r:r.url.endswith("/reschedule") and r.request.method=="POST") as res:
    page.get_by_role("button",name="Xác nhận đổi lịch").click()
   assert res.value.status==409
   expect(page.get_by_role("alert")).to_be_visible()
   expect(page.get_by_role("link",name="Hủy đơn hàng",exact=True)).to_have_count(0)
   expect(page.get_by_role("button",name="Đổi lịch giao nhận",exact=True)).to_have_count(0)
   expect(page.get_by_text("Lịch hiện tại: "+original,exact=True)).to_be_visible()
   if mode=="refresh-outage":
    expect(page.get_by_text("Chưa xác nhận được lịch và trạng thái đơn hàng mới nhất.",exact=False)).to_be_visible()
    page.screenshot(path=screens/f"stale-refresh-outage-{width}.png",full_page=True)
    page.unroute(route)
    page.get_by_role("button",name="Tải lại thông tin",exact=True).click()
   expect(header(page).get_by_text("Đã xác nhận",exact=True)).to_be_visible()
   expect(page.get_by_text("Đang vận chuyển",exact=True).first).to_be_visible()
   expect(page.get_by_role("link",name="Hủy đơn hàng",exact=True)).to_have_count(0)
   expect(page.get_by_text("Lịch hiện tại: "+original,exact=True)).to_be_visible()
   page.screenshot(path=screens/f"reconciled-{width}-{mode}.png",full_page=True)
   group=update_staff(staff,oid,group,"completed")
   # Explicit in-page reload must update header as well as group; no browser reload.
   page.get_by_role("button",name="Tải lại thông tin",exact=True).click()
   expect(header(page).get_by_text("Đã giao",exact=True)).to_be_visible()
   expect(page.get_by_text("Đã hoàn thành",exact=True).first).to_be_visible()
   expect(page.get_by_role("link",name="Hủy đơn hàng",exact=True)).to_have_count(0)
   expect(page.get_by_text("Lịch hiện tại: "+original,exact=True)).to_be_visible()
   final_reads=read_count();page.wait_for_timeout(350);assert read_count()==final_reads,"Unexpected recursive detail refresh"
   assert not errors,errors
   assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
   print(f"PASS R6-API-01 {width}px {mode}: stale reschedule rejected, original slot preserved, authoritative header + action refreshed",flush=True)
   page.close()
 staff.dispose()
 b.close()
