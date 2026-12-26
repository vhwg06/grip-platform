"""G09-SPLIT-01: legitimate same-product distinct-variant split groups, local disposable API only."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
url=os.environ["GRIP_URL"].rstrip("/")
assert url.startswith(("http://127.0.0.1:","http://localhost:"))
screens=Path(os.environ.get("GRIP_SCREENSHOTS","/tmp/grip-qa4-split"));screens.mkdir(parents=True,exist_ok=True)
def place(page):
 return page.evaluate("""async()=>{
 const o=(await fetch('/api/v1/checkout/options?zone=HCM').then(r=>r.json())).options.find(x=>x.id==='hcm-delivery');
 const items=[{product_id:'moc',variant_id:'natural',quantity:1},{product_id:'moc',variant_id:'dark',quantity:1}];
 const q=await fetch('/api/v1/checkout/quote',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({items,zone:'HCM',option_id:o.id,slot:o.slots[0]})}).then(r=>r.json());
 const r=await fetch('/api/v1/orders',{method:'POST',headers:{'Content-Type':'application/json','Idempotency-Key':crypto.randomUUID()},body:JSON.stringify({items,quote_id:q.id,customer_name:'QA split labels',phone:'0900001234',delivery_address:'QA local address',payment_method:'cod'})});
 if(!r.ok)throw Error(await r.text());return r.json()
 }""")
def staff_post(staff,path,data):
 r=staff.post(path,data=data);assert r.ok,(r.status,path);return r.json()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv("CHROMIUM") or None,headless=True,args=["--no-sandbox"])
 staff=p.request.new_context(base_url=url)
 assert staff.post("/api/v1/admin/session",data={"token":os.environ["ADMIN_TOKEN"]}).status==204
 for width in (390,1440):
  page=b.new_page(viewport={"width":width,"height":900});errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
  page.goto(url+"/#/orders");expect(page.get_by_role("heading",name="Bạn chưa có đơn hàng")).to_be_visible();order=place(page);oid=order["id"]
  natural=next(x for x in order["items"] if x["variant_id"]=="natural");dark=next(x for x in order["items"] if x["variant_id"]=="dark")
  root=f"/api/v1/admin/orders/{oid}"
  first=staff.get(root+"/fulfillment").json()["groups"][0]
  groups=staff_post(staff,root+f"/fulfillments/{first['id']}/split",{"version":first["version"],"items":[{"line_id":dark["line_id"],"quantity":1}]})["groups"]
  assert len(groups)==2
  n=next(g for g in groups if g["allocations"]==[{"line_id":natural["line_id"],"quantity":1}])
  d=next(g for g in groups if g["allocations"]==[{"line_id":dark["line_id"],"quantity":1}])
  different=next(x for x in d["reschedule_slots"] if x!=n["slot"])
  groups=staff_post(staff,root+f"/fulfillments/{d['id']}/reschedule",{"version":d["version"],"slot":different})["groups"]
  n=next(g for g in groups if g["id"]==n["id"]);d=next(g for g in groups if g["id"]==d["id"])
  assert staff.patch(root,data={"status":"confirmed"}).ok
  groups=staff.get(root+"/fulfillment").json()["groups"];n=next(g for g in groups if g["id"]==n["id"])
  groups=staff_post(staff,root+f"/fulfillments/{n['id']}/transition",{"version":n["version"],"status":"in_transit"})["groups"]
  n=next(g for g in groups if g["id"]==n["id"]);d=next(g for g in groups if g["id"]==d["id"])
  assert n["status"]=="in_transit" and d["status"]=="preparing" and n["slot"]!=d["slot"]
  page.goto(url+"/#/orders/"+oid)
  section=page.locator("section").filter(has=page.get_by_role("heading",name="Nhóm giao nhận",exact=True)).last
  expected_n=f"{natural['name']} · {natural['variant_label']} · SKU: {natural['sku']} × 1"
  expected_d=f"{dark['name']} · {dark['variant_label']} · SKU: {dark['sku']} × 1"
  nr=section.locator("article").filter(has_text=expected_n);dr=section.locator("article").filter(has_text=expected_d)
  expect(nr).to_have_count(1);expect(dr).to_have_count(1)
  expect(nr.get_by_text(expected_n,exact=True)).to_be_visible();expect(dr.get_by_text(expected_d,exact=True)).to_be_visible()
  expect(nr.get_by_text(expected_d,exact=True)).to_have_count(0);expect(dr.get_by_text(expected_n,exact=True)).to_have_count(0)
  expect(nr.get_by_text("Đang vận chuyển",exact=True)).to_be_visible();expect(dr.get_by_text("Đang chuẩn bị",exact=True)).to_be_visible()
  expect(nr.get_by_text("Lịch hiện tại: "+n["slot"],exact=True)).to_be_visible();expect(dr.get_by_text("Lịch hiện tại: "+d["slot"],exact=True)).to_be_visible()
  expect(page.get_by_role("link",name="Hủy đơn hàng",exact=True)).to_have_count(0)
  expect(nr.get_by_role("button",name="Đổi lịch giao nhận")).to_have_count(0)
  expect(dr.get_by_role("button",name="Đổi lịch giao nhận")).to_be_visible()
  assert not errors,errors
  assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
  page.screenshot(path=screens/f"split-labels-{width}.png",full_page=True)
  print(f"PASS G09-SPLIT-01 {width}px: {natural['sku']} vs {dark['sku']} exact historical allocation labels, independent dates/status/eligibility",flush=True)
  page.close()
 staff.dispose();b.close()
