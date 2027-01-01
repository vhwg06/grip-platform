"""R6-API-01 real disposable API/DB browser test: rejected stale reschedule
reconciles order header/action eligibility and groups, incl partial refresh outage.
"""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
url=os.environ["GRIP_URL"].rstrip("/")
assert url.startswith(("http://127.0.0.1:","http://localhost:"))
screens=Path(os.environ.get("GRIP_SCREENSHOTS","/tmp/grip-qa3-order-refresh"));screens.mkdir(parents=True,exist_ok=True)
def guest_cookie(page):
 # APIRequestContext and the page share the browser context cookie jar.
 # Compare the owner session token without exposing its value in any log.
 matches=[c for c in page.context.cookies([url+"/api/v1/"]) if c["name"]=="grip_sid"]
 assert len(matches)==1 and matches[0]["httpOnly"] and matches[0]["path"]=="/api/v1","fixture guest session cookie missing or invalid"
 token=matches[0]["value"]
 assert token,"empty fixture guest session"
 return token
def establish_guest(page):
 # A cold route starts a lazy history read. Let exactly one read establish
 # the guest cookie before navigation or the raw quote/placement fixture,
 # rather than racing multiple cookieless first requests.
 assert not any(c["name"]=="grip_sid" for c in page.context.cookies([url+"/api/v1/"])),"fixture browser context not fresh"
 initial=page.request.get(url+"/api/v1/orders")
 assert initial.status==200,"fixture guest bootstrap HTTP "+str(initial.status)
 assert initial.json()==[],"fixture guest history not empty"
 return guest_cookie(page)
def place(page):
 return page.evaluate("""async()=>{
 const available=await fetch('/api/v1/checkout/options?zone=HCM');
 if(available.status!==200)throw Error('fixture GET checkout/options HTTP '+available.status);
 const options=await available.json();
 const o=options.options.find(o=>o.id==='hcm-delivery');
 if(!o||!Array.isArray(o.slots)||!o.slots.length)throw Error('fixture delivery option unavailable');
 const items=[{product_id:'moc',variant_id:'natural',quantity:1}];
 const quoted=await fetch('/api/v1/checkout/quote',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({items,zone:'HCM',option_id:o.id,slot:o.slots[0]})});
 if(quoted.status!==200)throw Error('fixture POST checkout/quote HTTP '+quoted.status);
 const quote=await quoted.json();
 if(typeof quote.id!=='string'||!quote.id)throw Error('fixture quote identity missing');
 const r=await fetch('/api/v1/orders',{method:'POST',headers:{'Content-Type':'application/json','Idempotency-Key':crypto.randomUUID()},body:JSON.stringify({items,quote_id:quote.id,customer_name:'QA refresh',phone:'0900004321',delivery_address:'QA local address',payment_method:'cod'})});
 if(r.status!==201)throw Error('fixture POST orders HTTP '+r.status);
 return r.json()
 }""")
def header(page):return page.locator(".panel").filter(has=page.get_by_role("heading",name="Trạng thái đơn hàng",exact=True)).first
def parent_status(page,label,width,complete=False):
 # Keep the authoritative parent and group states distinct; this header
 # is a full-width well before the columns, never a synthetic milestone.
 hero=header(page)
 expect(hero).to_be_visible()
 expect(hero.get_by_role("heading",name="Trạng thái đơn hàng",level=2,exact=True)).to_have_css("font-size","12px")
 value=hero.get_by_text(label,exact=True)
 expect(value).to_be_visible()
 expect(value).to_have_css("font-size","20px" if width<=650 else "22px")
 expect(value).to_have_css("font-weight","600")
 expect(value).to_have_css("color","rgb(47, 107, 80)" if complete else "rgb(128, 95, 36)")
 expect(hero).to_have_css("background-color","rgb(230, 239, 231)" if complete else "rgb(241, 236, 228)")
 box=hero.bounding_box();grid=page.locator(".detail-grid").bounding_box();content=page.locator(".detail-grid>section").bounding_box();summary=page.locator("aside.order-commercial-summary").bounding_box()
 assert box and grid and content and summary
 assert abs(box["x"]-grid["x"])<.5 and abs(box["width"]-grid["width"])<.5,(box,grid)
 assert box["y"]+box["height"]<=min(content["y"],summary["y"])+.5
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
   session_token=establish_guest(page)
   page.goto(url+"/#/orders")
   assert guest_cookie(page)==session_token,"fixture guest session changed during route startup"
   order=place(page);oid=order["id"]
   assert guest_cookie(page)==session_token,"fixture guest session changed during quote/placement"
   page.goto(url+"/#/orders/"+oid)
   expect(header(page).get_by_text("Chờ xác nhận",exact=True)).to_be_visible()
   parent_status(page,"Chờ xác nhận",width)
   expect(page.get_by_role("link",name="Hủy đơn hàng",exact=True)).to_be_visible()
   read_count=lambda:sum(x.endswith("/api/v1/orders/"+oid) or x.endswith("/api/v1/orders/"+oid+"/fulfillment") for x in reads)
   initial_reads=read_count();assert initial_reads<=3,initial_reads
   page.wait_for_timeout(350);assert read_count()==initial_reads,"Unexpected recursive initial refresh"
   # Exact offered dates come from the current native group, not reference
   # sample times/count. Before any explicit confirmation the view is read-only.
   group=staff.get(f"/api/v1/admin/orders/{oid}/fulfillment").json()["groups"][0];original=group["slot"]
   offered=group["reschedule_slots"];assert offered
   customer_writes=[]
   page.on("request",lambda r:customer_writes.append(r.url) if r.method in ("POST","PUT","PATCH","DELETE") and "/api/v1/" in r.url else None)
   page.get_by_role("button",name="Đổi lịch giao nhận",exact=True).click()
   schedule=page.get_by_role("region",name="Đổi lịch giao nhận",exact=True)
   expect(header(page)).to_be_hidden()
   radios=schedule.get_by_role("radio");expect(radios).to_have_count(len(offered))
   assert [r.input_value() for r in radios.all()]==offered
   confirm=schedule.get_by_role("button",name="Xác nhận đổi lịch",exact=True);expect(confirm).to_be_disabled()
   def assert_rows():
    grid=schedule.locator(".dates").bounding_box();labels=schedule.locator(".dates label").all()
    rows=[r.bounding_box() for r in labels];assert grid and all(rows)
    for i,box in enumerate(rows):
     assert abs(box["x"]-grid["x"])<.5 and abs(box["width"]-grid["width"])<.5 and box["height"]>=47.5,(grid,box)
     if i:assert abs(box["y"]-rows[i-1]["y"]-rows[i-1]["height"]-16)<.5,rows
    c=confirm.bounding_box();assert c and abs(c["width"]-172)<.5
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
   assert_rows()
   if width==390 and mode=="normal":
    # Real offered dates are taller than a small viewport. Native keyboard
    # traversal must reveal every focused row above the sticky action without
    # a programmatic test scroll or a write.
    page.set_viewport_size({"width":320,"height":568});assert_rows()
    radios.first.focus();radios.first.press("Space")
    for i,radio in enumerate(radios.all()):
     if i:page.keyboard.press("ArrowDown")
     expect(radio).to_be_checked();expect(radio).to_be_focused()
     row=schedule.locator(".dates label").nth(i)
     expect(row).to_have_css("outline-width","2px")
     page.wait_for_function("e=>{const r=e.getBoundingClientRect(),a=e.closest('.schedule').querySelector('.action-strip').getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight+.5&&(r.bottom<=a.top+.5||r.top>=a.bottom-.5)}",arg=row.element_handle())
    expect(confirm).to_be_enabled()
    page.keyboard.press("Tab");expect(confirm).to_be_focused()
    page.keyboard.press("Shift+Tab");expect(radios.last).to_be_focused();expect(radios.last).to_be_checked()
    page.set_viewport_size({"width":width,"height":900})
   assert not customer_writes
   still=staff.get(f"/api/v1/admin/orders/{oid}/fulfillment").json()["groups"][0]
   assert (still["slot"],still["status"],still["version"])==(original,group["status"],group["version"])
   radios.first.check()
   assert not customer_writes
   assert staff.patch(f"/api/v1/admin/orders/{oid}",data={"status":"confirmed"}).ok
   # Parent status and group have both changed since the customer loaded detail.
   group=next(x for x in staff.get(f"/api/v1/admin/orders/{oid}/fulfillment").json()["groups"] if x["id"]==group["id"])
   group=update_staff(staff,oid,group,"in_transit")
   route="**/api/v1/orders/"+oid
   if mode=="refresh-outage":page.route(route,lambda r:r.abort("failed") if r.request.method=="GET" else r.continue_())
   with page.expect_response(lambda r:r.url.endswith("/reschedule") and r.request.method=="POST") as res:
    page.get_by_role("button",name="Xác nhận đổi lịch").click()
   assert res.value.status==409
   assert len(customer_writes)==1 and customer_writes[0].endswith("/reschedule"),customer_writes
   expect(page).to_have_url(url+"/#/orders/"+oid)
   result=page.get_by_role("region",name="Kết quả đổi lịch giao nhận",exact=True)
   expect(result.get_by_role("alert")).to_be_visible()
   expect(header(page)).to_be_hidden()
   expect(page.get_by_role("link",name="Hủy đơn hàng",exact=True)).to_have_count(0)
   expect(page.get_by_role("button",name="Đổi lịch giao nhận",exact=True)).to_have_count(0)
   # The rejected write must leave the original date and latest group version intact.
   current=staff.get(f"/api/v1/admin/orders/{oid}/fulfillment");assert current.ok
   readback=next(x for x in current.json()["groups"] if x["id"]==group["id"])
   assert (readback["slot"],readback["status"],readback["version"])==(original,"in_transit",group["version"])
   if mode=="refresh-outage":
    expect(result.get_by_role("heading",name="Không thể cập nhật lịch đã chọn",exact=True)).to_be_visible()
    expect(result.get_by_text("Chưa tải lại được trạng thái mới nhất. Không thể gửi lại lúc này.",exact=True)).to_be_visible()
    expect(result.get_by_text("Trạng thái đang được xác minh.",exact=True)).to_be_visible()
    expect(result.get_by_text("Lịch hiện tại:",exact=False)).to_have_count(0)
    page.screenshot(path=screens/f"stale-refresh-outage-{width}.png",full_page=True)
    page.unroute(route)
    result.get_by_role("button",name="Tải lại trạng thái",exact=True).click()
   expect(result.get_by_role("heading",name="Thao tác không còn khả dụng",exact=True)).to_be_visible()
   expect(result.get_by_text("Trạng thái mới nhất đã được tải lại.",exact=True)).to_be_visible()
   expect(result.locator(".current").get_by_text("Đã xác nhận",exact=True)).to_be_visible()
   formatted="/".join(original.split("-")[::-1])
   expect(result.locator(".current p").filter(has_text="Lịch hiện tại:")).to_have_text("Giao 1 · Đang vận chuyển · Lịch hiện tại: "+formatted)
   expect(result.get_by_role("button",name="Chọn lại ngày giao nhận",exact=True)).to_have_count(0)
   page.screenshot(path=screens/f"stale-result-{width}-{mode}.png",full_page=True)
   result.get_by_role("button",name="Xem lại đơn hàng",exact=True).click()
   expect(result).to_have_count(0)
   expect(header(page).get_by_text("Đã xác nhận",exact=True)).to_be_visible()
   parent_status(page,"Đã xác nhận",width)
   expect(page.get_by_text("Đang vận chuyển",exact=True).first).to_be_visible()
   expect(page.get_by_role("link",name="Hủy đơn hàng",exact=True)).to_have_count(0)
   expect(page.get_by_text("Lịch hiện tại: "+original,exact=True)).to_be_visible()
   page.screenshot(path=screens/f"reconciled-{width}-{mode}.png",full_page=True)
   group=update_staff(staff,oid,group,"completed")
   # Explicit in-page reload must update header as well as group; no browser reload.
   page.get_by_role("button",name="Tải lại thông tin",exact=True).click()
   expect(header(page).get_by_text("Đã giao",exact=True)).to_be_visible()
   parent_status(page,"Đã giao",width,complete=True)
   expect(page.get_by_text("Đã hoàn thành",exact=True).first).to_be_visible()
   expect(page.get_by_role("link",name="Hủy đơn hàng",exact=True)).to_have_count(0)
   expect(page.get_by_text("Lịch hiện tại: "+original,exact=True)).to_be_visible()
   final=staff.get(f"/api/v1/admin/orders/{oid}/fulfillment");assert final.ok
   final_group=next(x for x in final.json()["groups"] if x["id"]==group["id"])
   assert final_group["status"]=="completed" and final_group["slot"]==original
   final_reads=read_count();page.wait_for_timeout(350);assert read_count()==final_reads,"Unexpected recursive detail refresh"
   assert not errors,errors
   assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
   print(f"PASS R6-API-01 {width}px {mode}: stale reschedule rejected, original slot preserved, authoritative header + action refreshed",flush=True)
   page.close()
 staff.dispose()
 b.close()
