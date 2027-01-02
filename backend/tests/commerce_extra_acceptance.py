"""Run with the temporary local PostgreSQL/Redis fixture; synthetic orders only."""
import http.cookiejar, json, os, urllib.request, urllib.error, urllib.parse, uuid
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
# ORD-PUB-ACC-003/004: a separate synthetic guest may obtain only the
# verified public projection, and failure must not disclose order existence.
private_order_before=req(guest,"GET",path)
req(other,"GET",path,want=404)
r=req(other,"POST","/orders/lookup",{"reference":created["code"],"phone":body["phone"]})
assert r["code"]==created["code"] and "phone" not in r and "delivery_address" not in r and "id" not in r
assert set(r)=={"code","status","created_at","total_vnd","items","fulfillment_groups"}
assert r["status"]==private_order_before["status"] and r["total_vnd"]==private_order_before["total_vnd"]
assert r["items"]==[{"name":line["name"],"quantity":line["quantity"],"variant_label":line.get("variant_label")} for line in private_order_before["items"]]
assert r["fulfillment_groups"]==[{k:g[k] for k in ("label","method","slot","status")} for g in view["groups"]]
missing_reference="QA-NONEXISTENT-"+uuid.uuid4().hex[:16]
assert missing_reference!=created["code"] and 5<=len(missing_reference)<=32
wrong=req(other,"POST","/orders/lookup",{"reference":created["code"],"phone":"0900009999"},404)
missing=req(other,"POST","/orders/lookup",{"reference":missing_reference,"phone":"0900009999"},404)
assert wrong==missing=={"error":"Không tìm thấy."}
assert req(other,"POST","/orders/lookup",{"reference":created["code"],"phone":body["phone"]})==r
# Public verification never transfers ownership or private receipt access.
req(other,"GET",path,want=404)
req(other,"GET",path+"/receipt",want=404)
req(other,"GET",path+"/fulfillment",want=404)
assert req(guest,"GET",path)==private_order_before and req(guest,"GET",path+"/fulfillment")==view
print("PASS ORD-PUB-ACC-003/004: verified public projection, identical mismatch/missing 404, no grant of private access or mutation",flush=True)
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
    # ORD-RSC-004: use the first existing split group to distinguish current
    # ineligibility from the already-tested stale-version conflict. The date
    # was actually offered while this exact group was preparing.
    first_group=g["id"]==view["groups"][0]["id"]
    if first_group:
        preparing=req(guest,"GET",path+"/fulfillment")
        available=next(h for h in preparing["groups"] if h["id"]==g["id"])
        assert available["status"]=="preparing" and available["reschedule_slots"]
        offered_slot=available["reschedule_slots"][0]
        assert offered_slot!=available["slot"]
    p="/admin"+path+"/fulfillments/"+g["id"]+"/transition"
    v=req(staff,"POST",p,{"version":g["version"],"status":"in_transit"})
    assert not req(guest,"GET",path)["can_cancel"]
    x=next(h for h in v["groups"] if h["id"]==g["id"])
    if first_group:
        blocked_order=req(guest,"GET",path)
        blocked_fulfillment=req(guest,"GET",path+"/fulfillment")
        blocked=next(h for h in blocked_fulfillment["groups"] if h["id"]==g["id"])
        assert blocked_order["status"] in ("pending","confirmed") and not blocked_order["can_cancel"]
        assert blocked==x and blocked["status"]=="in_transit" and blocked["reschedule_slots"]==[]
        assert blocked["version"]==available["version"]+1 and blocked["slot"]==available["slot"]
        assert offered_slot!=blocked["slot"]
        blocked_receipt=req(guest,"GET",path+"/receipt");assert blocked_receipt==receipt
        rejected=req(guest,"POST",path+"/fulfillments/"+blocked["id"]+"/reschedule",{"slot":offered_slot,"version":blocked["version"]},409)
        assert rejected=={"error":"Lịch giao nhận đã thay đổi hoặc không còn có thể đổi lịch."}
        assert req(guest,"GET",path)==blocked_order
        assert req(guest,"GET",path+"/fulfillment")==blocked_fulfillment
        assert req(guest,"GET",path+"/receipt")==blocked_receipt
        print("PASS ORD-RSC-004 actual current-version ineligible group rejects previously offered date, no mutation to Order/groups/history/receipt",flush=True)
    req(staff,"POST",p,{"version":x["version"],"status":"completed"})
assert req(guest,"GET",path)["status"]=="delivered"
r=req(guest,"POST",path+"/support",{**case,"intent":"damaged"},(200,201))
# Observe only the established order owner's ordinary case collection.
# Submitted and in-review are already exercised by the existing fixture.
class OwnedSupportNoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return None

def assert_owned_support_case(owner,original,expected,status,next_step):
    fields={'id','order_id','line_id','quantity','intent','description','status','next_step','created_at','updated_at'}
    stable=('id','order_id','line_id','quantity','intent','description','created_at')
    assert isinstance(original,dict) and set(original)==fields and isinstance(expected,dict) and set(expected)==fields,'missing documented support case fixture projection'
    assert all(type(expected[k]) is type(original[k]) and expected[k]==original[k] for k in stable),'support case stable context changed'
    assert expected['status']==status and expected['next_step']==next_step,'support case fixture not at intended stage'
    try:
        parts=urllib.parse.urlsplit(base)
        loopback=(parts.scheme=='http' and parts.hostname in ('127.0.0.1','localhost')
                  and parts.username is None and parts.password is None
                  and parts.port is not None and 1<=parts.port<=65535
                  and parts.path=='/api/v1' and not parts.query and not parts.fragment)
    except ValueError:
        loopback=False
    assert loopback,'owned case read requires exact loopback API base'
    processors=[h for h in owner.handlers if isinstance(h,urllib.request.HTTPCookieProcessor)]
    assert len(processors)==1,'missing existing owner session processor'
    reader=urllib.request.build_opener(urllib.request.ProxyHandler({}),
        urllib.request.HTTPCookieProcessor(processors[0].cookiejar),OwnedSupportNoRedirect())
    url=base+'/support-cases'
    request=urllib.request.Request(url,method='GET',headers={'Accept':'application/json'})
    try:
        with reader.open(request,timeout=10) as response:
            response_status=response.status
            same_target=response.geturl()==url
            data=response.read(65537)
    except urllib.error.HTTPError as exc:
        response_status=exc.code
        exc.close()
        raise AssertionError('owned case read HTTP status '+str(response_status)) from None
    except Exception:
        raise AssertionError('owned case read failed') from None
    assert response_status==200 and same_target,'owned case read unexpected response'
    assert len(data)<=65536,'owned case read exceeds fixture response bound'
    try:
        rows=json.loads(data)
    except (ValueError,RecursionError):
        raise AssertionError('owned case read invalid JSON') from None
    assert isinstance(rows,list) and len(rows)==1 and isinstance(rows[0],dict),'expected existing singleton owned support case'
    item=rows[0]
    assert set(item)==fields,'owned case read differs from documented Case DTO'
    assert all(type(item[k]) is type(expected[k]) and item[k]==expected[k] for k in fields),'owned case read current projection mismatch'

assert isinstance(r,dict) and all(k in r for k in ('id','order_id','line_id','quantity','intent','description','created_at','updated_at')),'missing existing support case fixture'
assert isinstance(r['id'],str) and r['id'] and r['id']!=created['id'],'case reference missing or not distinct from order'
assert r['order_id']==created['id'] and r['line_id']==line['line_id'],'support case fixture source order or item differs'
assert type(r['quantity']) is int and r['quantity']==case['quantity'] and r['intent']=='damaged' and r['description']==case['description'],'support case fixture submitted values differ'
assert isinstance(r['created_at'],str) and r['created_at'] and isinstance(r['updated_at'],str) and r['updated_at'],'support case fixture timestamps missing'
other_cases=req(other,"GET","/support-cases");assert not other_cases
assert_owned_support_case(guest,r,r,"submitted",None)
updated=req(staff,"POST","/admin/support-cases/"+r["id"]+"/transition",{"status":"in_review","next_step":"QA next step"})
assert updated["status"]=="in_review" and updated["next_step"]
assert_owned_support_case(guest,r,updated,"in_review","QA next step")
print("PASS owned support case submitted and in-review projection; stable order/item and current customer-safe next step",flush=True)
req(staff,"POST","/admin/support-cases/"+r["id"]+"/transition",{"status":"closed"})
for _ in range(2):req(guest,"POST",path+"/returns",{"line_id":line["line_id"],"quantity":1,"reason":"QA two partial returns"},201)
req(guest,"POST",path+"/returns",{"line_id":line["line_id"],"quantity":1,"reason":"Exceeds historical quantity"},409)
print("PASS independent split transitions + cancel gate + owned support case + partial return cap",flush=True)
