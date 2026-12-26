"""Run with the temporary local PostgreSQL/Redis fixture; synthetic orders only."""
import http.cookiejar, json, os, urllib.request, urllib.error, uuid
base=os.environ["GRIP_TEST_API"].rstrip("/")
assert base.startswith(("http://127.0.0.1:","http://localhost:"))
def client():return urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def req(c,m,p,b=None,want=200,headers=None):
    h={"Accept":"application/json",**(headers or {})}
    if b is not None:h["Content-Type"]="application/json"
    r=urllib.request.Request(base+p,data=json.dumps(b).encode() if b is not None else None,headers=h,method=m)
    try:res=c.open(r,timeout=10)
    except urllib.error.HTTPError as err:res=err
    raw=res.read();assert res.status in ((want,) if isinstance(want,int) else want),(m,p,res.status,raw[:800])
    return json.loads(raw) if raw else None
guest,other,staff=client(),client(),client()
req(staff,"POST","/admin/session",{"token":os.environ["ADMIN_TOKEN"]},204)
i=[{"product_id":"moc","variant_id":"natural","quantity":2},{"product_id":"moc","variant_id":"dark","quantity":1}]
opt=next(o for o in req(guest,"GET","/checkout/options?zone=HCM")["options"] if o["id"]=="hcm-delivery")
q=req(guest,"POST","/checkout/quote",{"items":i,"zone":"HCM","option_id":opt["id"],"slot":opt["slots"][0]})
body={"items":i,"quote_id":q["id"],"customer_name":"QA Synthetic","phone":"0900001234","delivery_address":"QA synthetic","payment_method":"cod"}
key=str(uuid.uuid4())
created=req(guest,"POST","/orders",body,201,{"Idempotency-Key":key});path="/orders/"+created["id"]
assert req(guest,"POST","/orders",body,200,{"Idempotency-Key":key})["id"]==created["id"]
view=req(guest,"GET",path+"/fulfillment");group=view["groups"][0]
assert sum(x["quantity"] for x in group["allocations"])==3 and group["slot"]==opt["slots"][0]
req(other,"GET",path+"/fulfillment",want=404)
req(other,"GET",path+"/receipt",want=404)
r=req(other,"POST","/orders/lookup",{"reference":created["code"],"phone":body["phone"]})
assert r["code"]==created["code"] and "phone" not in r and "delivery_address" not in r and "id" not in r
req(other,"POST","/orders/lookup",{"reference":created["code"],"phone":"0900009999"},404)
print("PASS private fulfillment + safe lookup + idempotent placement",flush=True)
receipt=req(guest,"GET",path+"/receipt")
assert receipt["kind"]=="order_confirmation" and receipt["total_vnd"]==created["total_vnd"] and receipt["items"]==created["items"]
gpath=path+"/fulfillments/"+group["id"]
new_slot=group["reschedule_slots"][0]
view=req(guest,"POST",gpath+"/reschedule",{"slot":new_slot,"version":group["version"]})
updated=view["groups"][0];assert updated["slot"]==new_slot and updated["version"]>group["version"]
req(guest,"POST",gpath+"/reschedule",{"slot":opt["slots"][0],"version":group["version"]},409)
assert req(guest,"GET",path+"/receipt")==receipt
staff_slot=updated["reschedule_slots"][0]
req(other,"POST","/admin"+gpath+"/reschedule",{"slot":staff_slot,"version":updated["version"]},401)
staff_view=req(staff,"POST","/admin"+gpath+"/reschedule",{"slot":staff_slot,"version":updated["version"]})
req(staff,"POST","/admin"+gpath+"/reschedule",{"slot":new_slot,"version":updated["version"]},409)
updated=staff_view["groups"][0]
assert req(guest,"GET",path+"/fulfillment")["groups"][0]["slot"]==staff_slot
assert req(guest,"GET",path+"/receipt")==receipt
print("PASS staff reschedule, optimistic stale guard, customer projection and immutable receipts",flush=True)
line=next(l for l in created["items"] if l["variant_id"]=="natural")
case={"line_id":line["line_id"],"quantity":1,"intent":"missing","description":"QA missing item"}
req(guest,"POST",path+"/support",case,409)
req(guest,"POST",path+"/support",{**case,"line_id":str(uuid.uuid4())},409)
print("PASS canonical history + reschedule optimistic concurrency + missing-item delivery gate",flush=True)
view=req(staff,"POST","/admin"+gpath+"/split",{"version":updated["version"],"items":[{"line_id":line["line_id"],"quantity":1}]})
assert len(view["groups"])==2
assert sum(a["quantity"] for g in view["groups"] for a in g["allocations"])==3
assert sum(a["quantity"] for g in view["groups"] for a in g["allocations"] if a["line_id"]==line["line_id"])==2
for g in view["groups"]:
    p="/admin"+path+"/fulfillments/"+g["id"]+"/transition"
    v=req(staff,"POST",p,{"version":g["version"],"status":"in_transit"})
    assert not req(guest,"GET",path)["can_cancel"]
    x=next(h for h in v["groups"] if h["id"]==g["id"])
    req(staff,"POST",p,{"version":x["version"],"status":"completed"})
assert req(guest,"GET",path)["status"]=="delivered"
r=req(guest,"POST",path+"/support",{**case,"intent":"damaged"},(200,201))
other_cases=req(other,"GET","/support-cases");assert not other_cases
assert req(guest,"GET","/support-cases")[0]["id"]==r["id"]
updated=req(staff,"POST","/admin/support-cases/"+r["id"]+"/transition",{"status":"in_review","next_step":"QA next step"})
assert updated["status"]=="in_review" and updated["next_step"]
req(staff,"POST","/admin/support-cases/"+r["id"]+"/transition",{"status":"closed"})
for _ in range(2):req(guest,"POST",path+"/returns",{"line_id":line["line_id"],"quantity":1,"reason":"QA two partial returns"},201)
req(guest,"POST",path+"/returns",{"line_id":line["line_id"],"quantity":1,"reason":"Exceeds historical quantity"},409)
print("PASS independent split transitions + cancel gate + owned support case + partial return cap",flush=True)
