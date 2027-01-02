"""R6-API-01 real disposable API/DB browser test: rejected stale reschedule
reconciles order header/action eligibility and groups, incl partial refresh outage.
"""
import os,json,hashlib
from pathlib import Path
from contextlib import ExitStack
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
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
STALE_NATIVE={
 720:("968:5291","Screen-Order-action-Stale-failure-Desktop-720__968-5291.svg","bcdcdb3c5a24d4e3b45c0a0d0f1e805037d628ac",64,138,592,218),
 390:("968:5292","Screen-Order-action-Stale-failure-Mobile-390__968-5292.svg","9dcc809d99d1ac775bb225d641984da58dde05ea",24,132,342,250),
}
STALE_ERROR="Lịch giao nhận đã thay đổi hoặc không còn có thể đổi lịch."
def stale_png(node,kind,data):
 assert len(data)<=65536 and data.startswith(b'\x89PNG\r\n\x1a\n')
 name=node.replace(':','-')+'-'+kind+'.png'
 (Path.cwd()/name).write_bytes(data)
 return {"kind":kind,"filename":name,"sha256":hashlib.sha256(data).hexdigest(),"dimensions":[int.from_bytes(data[16:20],"big"),int.from_bytes(data[20:24],"big")]}
def capture_stale_warning(browser,page,oid):
 old=page.viewport_size;width=720 if old["width"]==1440 else 390
 node,filename,sha,x,y,w,h=STALE_NATIVE[width]
 assert old["width"] in (390,1440) and old["height"]==900
 native={"width":width,"height":760}
 source=Path(__file__).resolve().parents[3]/"figma/06-module-order/public-order-detail-understand-and-act"/filename
 raw=source.read_bytes()
 assert hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==sha
 svg=ET.fromstring(raw)
 assert (int(svg.attrib["width"]),int(svg.attrib["height"]))==(width,760)
 rects=[r.attrib for r in svg.iter() if r.tag.rsplit('}',1)[-1]=="rect"]
 assert any(r.get("x")==str(x) and r.get("y")==str(y) and r.get("width")==str(w) and r.get("height")==str(h) and r.get("rx")=="14" and r.get("fill")=="#F3E4DF" for r in rects)
 assert urlsplit(page.url).fragment=="/orders/"+oid
 try:
  page.set_viewport_size(native)
  assert page.evaluate("devicePixelRatio")==1
  result=page.get_by_role("region",name="Kết quả đổi lịch giao nhận",exact=True)
  warning=result.locator(".warning[role=alert]")
  expect(warning).to_have_count(1);expect(warning).to_be_visible()
  expect(warning.locator("small")).to_have_text("ĐƠN HÀNG ĐÃ THAY ĐỔI")
  expect(warning.get_by_role("heading",name="Thao tác không còn khả dụng",exact=True)).to_be_visible()
  expect(warning.get_by_text(STALE_ERROR,exact=True)).to_be_visible()
  expect(warning.locator(".warning-note")).to_have_text("Trạng thái mới nhất đã được tải lại.")
  safe="ĐƠN HÀNG ĐÃ THAY ĐỔI Thao tác không còn khả dụng "+STALE_ERROR+" Trạng thái mới nhất đã được tải lại."
  assert " ".join(warning.inner_text().split())==safe
  assert warning.locator("small").count()==1 and warning.locator("h1").count()==1 and warning.locator("p").count()==2
  assert warning.locator("a,button,input,textarea,select,img,svg,iframe,canvas").count()==0
  expect(warning).to_have_css("background-color","rgb(243, 228, 223)")
  expect(warning).to_have_css("border-radius","14px")
  warning.scroll_into_view_if_needed()
  box=warning.bounding_box();assert box
  assert abs(box["x"]-x)<=1 and abs(box["width"]-w)<=1 and box["height"]>=h
  assert box["x"]>=0 and box["y"]>=0 and box["x"]+box["width"]<=width and box["y"]+box["height"]<=760
  assert warning.evaluate("""(e)=>{
    const r=e.getBoundingClientRect();
    return [[r.x+6,r.y+6],[r.x+r.width/2,r.y+r.height/2],[r.right-6,r.bottom-6]].every(([x,y])=>{
      const hit=document.elementFromPoint(x,y);return !!hit&&(hit===e||e.contains(hit));
    });
  }""")
  assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
  scroll=page.evaluate("window.scrollY")
  context=browser.new_context(viewport=native,device_scale_factor=1,offline=True)
  try:
   sp=context.new_page();sp.goto(source.as_uri())
   assert sp.locator("svg").bounding_box()=={"x":0,"y":0,"width":width,"height":760}
   source_png=sp.screenshot(clip={"x":x,"y":y,"width":w,"height":h},animations="disabled")
  finally:context.close()
  assert " ".join(warning.inner_text().split())==safe
  assert warning.bounding_box()==box and page.evaluate("window.scrollY")==scroll
  actual_png=warning.screenshot(animations="disabled")
  assert page.evaluate("window.scrollY")==scroll
  captures=[stale_png(node,"source-stale-warning",source_png),stale_png(node,"actual-stale-warning",actual_png)]
  data={"node":node,"source_blob":sha,"viewport":native,"dpr":1,"route":"/#/orders/:synthetic-order-id",
        "fixture":"real local synthetic delivery with stale selection and current in-transit group",
        "state":"reschedule rejected, freshly verified unavailable","commit":os.environ.get("GITHUB_SHA"),
        "source_crop":{"x":x,"y":y,"width":w,"height":h},"actual_crop":box,"actual_scroll_y":scroll,
        "metrics":{"background":warning.evaluate("(e)=>getComputedStyle(e).backgroundColor"),
                   "heading":warning.locator("h1").bounding_box(),"focus_visible":warning.locator("h1").evaluate("(e)=>e.matches(':focus-visible')")},
        "screenshots":captures,"copy":{"shared_title":"Thao tác không còn khả dụng","source_explanation":"Đơn hàng đã chuyển sang bước tiếp theo trước khi yêu cầu được gửi." if width==720 else "Đơn hàng đã chuyển bước trước khi gửi.","actual_backend_explanation":STALE_ERROR,
                                       "verified_note":"Trạng thái mới nhất đã được tải lại."},
        "scope":"generic stale warning only; source illustrative explanation differs from actual backend message; exclude current order/group reference, date, neighboring actions; no full-frame claim"}
  (Path.cwd()/(node.replace(':','-')+'-stale-native.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
  print("STALE_RESCHEDULE_NATIVE "+json.dumps(data,separators=(",",":")),flush=True)
 finally:page.set_viewport_size(old)

with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv("CHROMIUM") or None,headless=True,args=["--no-sandbox"])
 staff=p.request.new_context(base_url=url)
 assert staff.post("/api/v1/admin/session",data={"token":os.environ["ADMIN_TOKEN"]}).status==204
 for width in (390,1440):
  for mode in ("normal","refresh-outage"):
   page=b.new_page(viewport={"width":width,"height":900},device_scale_factor=1);errors=[];reads=[];page.on("pageerror",lambda e:errors.append(str(e)));page.on("request",lambda r:reads.append(r.url) if r.method=="GET" else None)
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
   stale_version=still["version"];stale_slot=radios.first.input_value()
   assert stale_slot==offered[0] and stale_slot!=original
   assert staff.patch(f"/api/v1/admin/orders/{oid}",data={"status":"confirmed"}).ok
   # Parent status and group have both changed since the customer loaded detail.
   group=next(x for x in staff.get(f"/api/v1/admin/orders/{oid}/fulfillment").json()["groups"] if x["id"]==group["id"])
   group=update_staff(staff,oid,group,"in_transit")
   detail_path="/api/v1/orders/"+oid
   action_path=detail_path+"/fulfillments/"+group["id"]+"/reschedule"
   def owned_json(path):
    response=page.request.get(url+path);assert response.status==200;return response.json()
   before_order=owned_json(detail_path);before_fulfillment=owned_json(detail_path+"/fulfillment");before_receipt=owned_json(detail_path+"/receipt")
   assert before_order["status"]=="confirmed" and not before_order["can_cancel"]
   current_group=next(g for g in before_fulfillment["groups"] if g["id"]==group["id"])
   assert current_group==group and group["status"]=="in_transit" and group["version"]>stale_version and group["slot"]==original and group["reschedule_slots"]==[]
   assert before_receipt["kind"]=="order_confirmation" and before_receipt["items"]==before_order["items"] and before_receipt["snapshot"]==before_order["checkout_snapshot"] and before_receipt["total_vnd"]==before_order["total_vnd"]
   route="**/api/v1/orders/"+oid
   if mode=="refresh-outage":page.route(route,lambda r:r.abort("failed") if r.request.method=="GET" else r.continue_())
   def get_order_response(r):
    return r.request.method=="GET" and urlsplit(r.url).path==detail_path
   def get_fulfillment_response(r):
    return r.request.method=="GET" and urlsplit(r.url).path==detail_path+"/fulfillment"
   with ExitStack() as fresh:
    if mode=="normal":
     actual_order=fresh.enter_context(page.expect_response(get_order_response))
     actual_fulfillment=fresh.enter_context(page.expect_response(get_fulfillment_response))
    with page.expect_response(lambda r:r.url.endswith("/reschedule") and r.request.method=="POST") as res:
     page.get_by_role("button",name="Xác nhận đổi lịch").click()
   assert res.value.status==409
   assert urlsplit(res.value.url).path==action_path and res.value.request.post_data_json=={"slot":stale_slot,"version":stale_version}
   assert res.value.json()=={"error":STALE_ERROR}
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
    with page.expect_response(get_order_response) as actual_order:
     with page.expect_response(get_fulfillment_response) as actual_fulfillment:
      result.get_by_role("button",name="Tải lại trạng thái",exact=True).click()
   assert actual_order.value.status==200 and actual_order.value.json()==before_order
   assert actual_fulfillment.value.status==200 and actual_fulfillment.value.json()==before_fulfillment
   assert owned_json(detail_path)==before_order and owned_json(detail_path+"/fulfillment")==before_fulfillment
   assert owned_json(detail_path+"/receipt")==before_receipt and guest_cookie(page)==session_token
   expect(result.get_by_role("heading",name="Thao tác không còn khả dụng",exact=True)).to_be_visible()
   expect(result.get_by_text("Trạng thái mới nhất đã được tải lại.",exact=True)).to_be_visible()
   expect(result.locator(".current").get_by_text("Đã xác nhận",exact=True)).to_be_visible()
   formatted="/".join(original.split("-")[::-1])
   expect(result.locator(".current p").filter(has_text="Lịch hiện tại:")).to_have_text("Giao 1 · Đang vận chuyển · Lịch hiện tại: "+formatted)
   expect(result.get_by_role("button",name="Chọn lại ngày giao nhận",exact=True)).to_have_count(0)
   if mode=="normal":
    capture_stale_warning(b,page,oid)
    assert page.viewport_size=={"width":width,"height":900}
   assert customer_writes==[url+action_path]
   print(f"PASS ORD-RSC-004 {width}px {mode}: actual stale slot/version POST409, authentic owned current state no action, unchanged order/group/history/receipt",flush=True)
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
