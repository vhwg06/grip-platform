"""Run with the temporary local PostgreSQL/Redis fixture; synthetic orders only."""
import http.cookiejar, json, os, urllib.request, urllib.error, urllib.parse, uuid
from datetime import date, datetime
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
# ORD-ACT-001: establish the current positive authority, before any action.
assert private_order_before==created and private_order_before["status"]=="pending"
assert private_order_before["can_cancel"] is True and private_order_before["can_return"] is False
assert len(view["groups"])==1 and group["status"]=="preparing"
assert group["reschedule_slots"] and group["slot"] not in group["reschedule_slots"]
assert req(guest,"GET","/orders")==[private_order_before]

# ORD-HIS-003: exact public timeline projection from the already owned
# real Order. No actor/operator/audit values may be exposed by either kind
# of event. Validate the dates without printing any raw event or identity.
def owner_fulfillment_read():
    try: return req(guest,"GET",path+"/fulfillment")
    except Exception: raise AssertionError("owned fixture timeline read failed") from None

def valid_timestamp(value):
    if not isinstance(value,str) or not value:return False
    try:
        stamp=datetime.fromisoformat(value.replace("Z","+00:00"))
        return stamp.tzinfo is not None and stamp.utcoffset() is not None
    except (ValueError,OverflowError):return False

def valid_slot(value):
    if not isinstance(value,str):return False
    try:return date.fromisoformat(value).isoformat()==value
    except ValueError:return False

def assert_public_timeline(projection):
    assert isinstance(projection,dict) and set(projection)=={"groups","history"}
    history=projection["history"];groups=projection["groups"]
    assert isinstance(history,list) and history
    assert isinstance(groups,list) and groups
    for event in history:
        assert isinstance(event,dict) and set(event)=={"status","created_at"},"unexpected customer order-history fields"
        assert isinstance(event["status"],str) and event["status"] and valid_timestamp(event["created_at"])
    for row in groups:
        assert isinstance(row["events"],list)
        for event in row["events"]:
            assert isinstance(event,dict) and set(event)=={"event","slot","created_at"},"unexpected customer fulfillment-history fields"
            assert isinstance(event["event"],str) and event["event"] and valid_slot(event["slot"]) and valid_timestamp(event["created_at"])

assert_public_timeline(view)
base_history=view["history"]
assert [event["status"] for event in base_history]==["pending"]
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
assert_public_timeline(view)
assert view["history"]==base_history
assert len(updated["events"])==len(group["events"])+1 and updated["events"][:-1]==group["events"]
assert updated["events"][-1]["event"]=="rescheduled" and updated["events"][-1]["slot"]==new_slot
staff_events_before=updated["events"]
req(guest,"POST",gpath+"/reschedule",{"slot":opt["slots"][0],"version":group["version"]},409)
assert req(guest,"GET",path+"/receipt")==receipt
staff_slot=updated["reschedule_slots"][0]
req(other,"POST","/admin"+gpath+"/reschedule",{"slot":staff_slot,"version":updated["version"]},401)
staff_view=req(staff,"POST","/admin"+gpath+"/reschedule",{"slot":staff_slot,"version":updated["version"]})
req(staff,"POST","/admin"+gpath+"/reschedule",{"slot":new_slot,"version":updated["version"]},409)
updated=staff_view["groups"][0]
assert req(guest,"GET",path+"/fulfillment")["groups"][0]["slot"]==staff_slot
# Genuine staff reschedule appended exactly one event to the public owner
# timeline, with the actual accepted date but no operator identity/metadata.
owner_staff_view=owner_fulfillment_read()
assert owner_staff_view==staff_view
assert_public_timeline(owner_staff_view)
assert owner_staff_view["history"]==base_history
assert len(updated["events"])==len(staff_events_before)+1 and updated["events"][:-1]==staff_events_before
assert updated["events"][-1]["event"]=="rescheduled" and updated["events"][-1]["slot"]==staff_slot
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
split_owner=owner_fulfillment_read()
assert split_owner==view
assert_public_timeline(split_owner)
assert split_owner["history"]==base_history
original_group=next(g for g in split_owner["groups"] if g["id"]==updated["id"])
new_group=next(g for g in split_owner["groups"] if g["id"]!=updated["id"])
assert original_group["events"][:-1]==updated["events"] and len(original_group["events"])==len(updated["events"])+1
assert original_group["events"][-1]["event"]=="split" and original_group["events"][-1]["slot"]==staff_slot
assert len(new_group["events"])==1 and new_group["events"][0]["event"]=="created" and new_group["events"][0]["slot"]==staff_slot
# ORD-FUL-002 and ORD-HIS-002: the actual concise parent projection is
# derived without erasing independent split group detail. Parent history
# is supplemental: no premature delivered status while any group remains.
first_id,second_id=[g["id"] for g in split_owner["groups"]]
assert first_id!=second_id
expected_allocations={g["id"]:g["allocations"] for g in split_owner["groups"]}
expected_purchase_quantities={item["line_id"]:item["quantity"] for item in created["items"]}
assert len(expected_purchase_quantities)==2 and sum(expected_purchase_quantities.values())==3
def current_summary_read(route):
    assert route in (path,"/orders","/orders/page?limit=1",path+"/receipt"),"unexpected fixture summary read"
    try:return req(guest,"GET",route)
    except Exception:raise AssertionError("owned fixture summary read failed") from None

def assert_split_summary(projection,states,parent,can_cancel,can_return):
    assert_public_timeline(projection)
    assert set(states)=={first_id,second_id}
    groups={g["id"]:g for g in projection["groups"]}
    assert len(projection["groups"])==len(groups)==2 and set(groups)=={first_id,second_id}
    assert {gid:g["status"] for gid,g in groups.items()}==states
    assert {gid:g["allocations"] for gid,g in groups.items()}==expected_allocations
    conserved={}
    for g in groups.values():
        for allocation in g["allocations"]:
            assert allocation["line_id"] in expected_purchase_quantities and type(allocation["quantity"]) is int and allocation["quantity"]>0
            conserved[allocation["line_id"]]=conserved.get(allocation["line_id"],0)+allocation["quantity"]
    assert conserved==expected_purchase_quantities
    assert (parent=="delivered")==all(state=="completed" for state in states.values())
    detail=current_summary_read(path)
    expected={**private_order_before,"status":parent,"can_cancel":can_cancel,"can_return":can_return}
    assert detail==expected
    assert current_summary_read("/orders")==[detail]
    assert current_summary_read("/orders/page?limit=1")=={"orders":[detail],"next_cursor":None}
    if parent=="pending":
        assert projection["history"]==base_history
    else:
        assert projection["history"][:-1]==base_history and len(projection["history"])==len(base_history)+1
        assert projection["history"][-1]["status"]=="delivered"
    assert current_summary_read(path+"/receipt")==receipt

assert_split_summary(split_owner,{first_id:"preparing",second_id:"preparing"},"pending",True,False)
for g in view["groups"]:
    # ORD-RSC-004: use the first existing split group to distinguish current
    # ineligibility from the already-tested stale-version conflict. The date
    # was actually offered while this exact group was preparing.
    first_group=g["id"]==view["groups"][0]["id"]
    if first_group:
        preparing=req(guest,"GET",path+"/fulfillment")
        available=next(h for h in preparing["groups"] if h["id"]==g["id"])
        assert available["status"]=="preparing" and available["reschedule_slots"]
        assert req(guest,"GET",path)["can_cancel"] is True
        offered_slot=available["reschedule_slots"][0]
        assert offered_slot!=available["slot"]
    p="/admin"+path+"/fulfillments/"+g["id"]+"/transition"
    v=req(staff,"POST",p,{"version":g["version"],"status":"in_transit"})
    assert not req(guest,"GET",path)["can_cancel"]
    x=next(h for h in v["groups"] if h["id"]==g["id"])
    transit_owner=owner_fulfillment_read()
    assert transit_owner==v
    assert_public_timeline(transit_owner)
    assert transit_owner["history"]==base_history
    assert x["events"][:-1]==g["events"] and len(x["events"])==len(g["events"])+1
    assert x["events"][-1]["event"]=="in_transit" and x["events"][-1]["slot"]==g["slot"]
    transit_states={first_id:"in_transit",second_id:"preparing"} if first_group else {first_id:"completed",second_id:"in_transit"}
    assert_split_summary(transit_owner,transit_states,"pending",False,False)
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
        print("PASS ORD-ACT-001 initial actual cancel/reschedule authority, current staff-transition authority revoked, existing current-version ineligible replay rejected without mutation",flush=True)
    req(staff,"POST",p,{"version":x["version"],"status":"completed"})
    completed_owner=owner_fulfillment_read()
    assert_public_timeline(completed_owner)
    completed=next(h for h in completed_owner["groups"] if h["id"]==g["id"])
    assert completed["status"]=="completed"
    assert completed["events"][:-1]==x["events"] and len(completed["events"])==len(x["events"])+1
    assert completed["events"][-1]["event"]=="completed" and completed["events"][-1]["slot"]==g["slot"]
    if first_group: assert completed_owner["history"]==base_history
    if first_group:
        # Nonvacuous partial fulfillment: one completed group, the other
        # still preparing; current concise parent view must not say delivered.
        assert_split_summary(completed_owner,{first_id:"completed",second_id:"preparing"},"pending",False,False)
    else:
        assert_split_summary(completed_owner,{first_id:"completed",second_id:"completed"},"delivered",False,True)
assert req(guest,"GET",path)["status"]=="delivered"
delivered_owner=owner_fulfillment_read()
assert_public_timeline(delivered_owner)
assert delivered_owner==completed_owner
assert [g["status"] for g in delivered_owner["groups"]]==["completed","completed"]
assert delivered_owner["history"][:-1]==base_history and len(delivered_owner["history"])==len(base_history)+1
assert delivered_owner["history"][-1]["status"]=="delivered"
delivered_order=req(guest,"GET",path)
assert delivered_order["can_cancel"] is False and delivered_order["can_return"] is True
assert req(guest,"GET","/orders")==[delivered_order] and req(guest,"GET",path+"/receipt")==receipt
print("PASS ORD-HIS-003 exact owner timeline allowlists and nonempty actual staff reschedule/split/transit/completion events, prior parent history preserved, no operator/audit metadata",flush=True)
print("PASS ORD-FUL-002/ORD-HIS-002 actual five split stages, exact parent summary in full/paged/detail, nonvacuous partial fulfillment remains pending, conserved group allocations and supplemental history, final delivered only after both groups, immutable receipt",flush=True)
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
