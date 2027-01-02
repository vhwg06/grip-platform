"""Run against a fresh ephemeral GRIP database only. All values are synthetic."""
import os,json,uuid,urllib.request,urllib.error,urllib.parse,http.cookiejar,sys
base=os.environ["GRIP_TEST_API"].rstrip("/")
if not base.startswith(("http://127.0.0.1:","http://localhost:")):
    raise RuntimeError("Acceptance fixtures only run on localhost")
def client():
    return urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def request(c,method,path,body=None,want=200,extra=None):
    headers={"Accept":"application/json",**(extra or {})}
    if body is not None:headers["Content-Type"]="application/json"
    req=urllib.request.Request(base+path,data=None if body is None else json.dumps(body).encode(),headers=headers,method=method)
    try:r=c.open(req,timeout=8)
    except urllib.error.HTTPError as e:r=e
    raw=r.read();ok=(want,) if isinstance(want,int) else want
    assert r.status in ok,(method,path,r.status,raw[:1000].decode(errors="replace"),ok)
    return json.loads(raw) if raw else None
user,guest,other,staff,support=client(),client(),client(),client(),client()
def login(c,email=None):return request(c,"POST","/auth/login",{"email":email or os.environ["GRIP_TEST_EMAIL"],"password":os.environ["GRIP_TEST_PASSWORD"]})
# Scoped same-owner Order snapshot and Return read observations only.
# They do not perform placement or change any lifecycle state.
class OwnedSnapshotNoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def exact_snapshot_json(current, placed):
    # Python's ordinary equality treats bool/int and int/float as equal.
    # Preserve exact JSON value types throughout the historical snapshot.
    if type(current) is not type(placed):
        return False
    if isinstance(current,dict):
        return current.keys()==placed.keys() and all(exact_snapshot_json(current[k],placed[k]) for k in current)
    if isinstance(current,list):
        return len(current)==len(placed) and all(exact_snapshot_json(a,b) for a,b in zip(current,placed))
    return current==placed

def owned_snapshot_reader(owner):
    owner_processors=[h for h in owner.handlers if isinstance(h,urllib.request.HTTPCookieProcessor)]
    assert len(owner_processors)==1, "missing existing owner session processor"
    reader=urllib.request.build_opener(urllib.request.ProxyHandler({}),
        urllib.request.HTTPCookieProcessor(owner_processors[0].cookiejar),OwnedSnapshotNoRedirect())
    return reader

def assert_owned_order_snapshot(owner, placed):
    stable=("id","code","created_at","items","total_vnd","checkout_snapshot",
            "customer_name","phone","customer_email","delivery_address","payment_method","note")
    assert isinstance(placed,dict) and all(k in placed for k in stable), "missing original synthetic purchase snapshot fixture"
    assert isinstance(placed["items"],list) and len(placed["items"])==2 and isinstance(placed["checkout_snapshot"],dict), "missing original synthetic two-line purchase fixture"
    assert type(placed["total_vnd"]) is int and (placed["customer_email"] is None or isinstance(placed["customer_email"],str)), "invalid original purchase snapshot fixture"
    try:
        order_id=placed["id"]
        valid_id=isinstance(order_id,str) and str(uuid.UUID(order_id))==order_id
        parts=urllib.parse.urlsplit(base)
        loopback=(parts.scheme=="http" and parts.hostname in ("127.0.0.1","localhost")
                  and parts.username is None and parts.password is None
                  and parts.port is not None and 1<=parts.port<=65535
                  and parts.path=="/api/v1" and not parts.query and not parts.fragment)
    except (ValueError,TypeError):
        valid_id=loopback=False
    assert valid_id and loopback, "owned order read requires original fixture identity and exact loopback API base"
    reader=owned_snapshot_reader(owner)
    url=base+"/orders/"+order_id
    req=urllib.request.Request(url,method="GET",headers={"Accept":"application/json"})
    try:
        with reader.open(req,timeout=8) as res:
            status=res.status
            same_target=res.geturl()==url
            body=res.read(65537)
    except urllib.error.HTTPError as exc:
        status=exc.code
        exc.close()
        raise AssertionError("owned order snapshot HTTP status "+str(status)) from None
    except Exception:
        raise AssertionError("owned order snapshot read failed") from None
    assert status==200 and same_target, "owned order snapshot unexpected response"
    assert len(body)<=65536, "owned order snapshot exceeds fixture response bound"
    try:
        current=json.loads(body)
    except ValueError:
        raise AssertionError("owned order snapshot invalid JSON") from None
    assert isinstance(current,dict) and all(k in current for k in stable), "owned order snapshot missing documented fields"
    # Compare purchase-time facts, not dynamic lifecycle flags/status. Report
    # only fixed labels, never the synthetic buyer/contact/address or IDs.
    assert all(exact_snapshot_json(current[k],placed[k]) for k in stable), "owned order purchase snapshot changed after profile edit"

def assert_owned_return_snapshot(owner,original,placed,source_line,expected_status):
    stable=("id","order_id","line_id","product_id","quantity","reason","created_at")
    fields=set(stable+("status",))
    assert expected_status in ("requested","approved"), "unexpected owned return observation stage"
    assert isinstance(original,dict) and original.keys()==fields and original["status"]=="requested", "missing original public return fixture"
    assert isinstance(placed,dict) and isinstance(source_line,dict) and all(k in source_line for k in ("line_id","product_id")), "missing original purchase line fixture"
    for value in (original["id"],original["order_id"],original["line_id"]):
        try:
            known=isinstance(value,str) and str(uuid.UUID(value))==value
        except (ValueError,TypeError):
            known=False
        assert known, "missing original public return identity"
    assert exact_snapshot_json(original["order_id"],placed.get("id")) and exact_snapshot_json(original["line_id"],source_line["line_id"]) and exact_snapshot_json(original["product_id"],source_line["product_id"]) and original["product_id"]=="moc", "public return relation differs from original purchase line"
    assert type(original["quantity"]) is int and original["quantity"]==1 and original["reason"]=="Không phù hợp", "public return differs from known quantity or reason fixture"
    assert isinstance(original["created_at"],str) and original["created_at"], "missing original return creation time"
    try:
        parts=urllib.parse.urlsplit(base)
        loopback=(parts.scheme=="http" and parts.hostname in ("127.0.0.1","localhost")
                  and parts.username is None and parts.password is None
                  and parts.port is not None and 1<=parts.port<=65535
                  and parts.path=="/api/v1" and not parts.query and not parts.fragment)
    except (ValueError,TypeError):
        loopback=False
    assert loopback, "owned return read requires exact loopback API base"
    reader=owned_snapshot_reader(owner)
    url=base+"/returns"
    req=urllib.request.Request(url,method="GET",headers={"Accept":"application/json"})
    try:
        with reader.open(req,timeout=8) as res:
            status=res.status
            same_target=res.geturl()==url
            body=res.read(65537)
    except urllib.error.HTTPError as exc:
        status=exc.code
        exc.close()
        raise AssertionError("owned return read HTTP status "+str(status)) from None
    except Exception:
        raise AssertionError("owned return read failed") from None
    assert status==200 and same_target, "owned return read unexpected response"
    assert len(body)<=65536, "owned return read exceeds fixture response bound"
    try:
        rows=json.loads(body)
    except (ValueError,RecursionError):
        raise AssertionError("owned return read invalid JSON") from None
    assert isinstance(rows,list) and len(rows)==1 and isinstance(rows[0],dict) and rows[0].keys()==fields, "expected singleton documented public return projection"
    current=rows[0]
    assert current["status"]==expected_status, "owned return status differs from existing fixture stage"
    assert all(exact_snapshot_json(current[k],original[k]) for k in stable), "owned return immutable request facts changed"

def ok(name):print("PASS",name,flush=True)
assert request(user,"GET","/products")[0]["id"]=="moc"
p=request(user,"GET","/products/moc");assert "stock" not in p and "stock" not in p["variants"][0] and p["default_variant_id"]=="natural"
request(user,"GET","/admin/products",want=401);request(user,"GET","/me",want=401)
request(user,"POST","/auth/register",{},404)
request(user,"POST","/auth/login",{"email":os.environ["GRIP_TEST_EMAIL"],"password":"invalid"},401)
account=login(user);assert request(user,"GET","/me")["id"]==account["id"]
request(user,"POST","/auth/login",{},403,{"Origin":"https://outside.example.invalid"})
request(staff,"POST","/admin/session",{"token":os.environ["ADMIN_TOKEN"]},204)
request(support,"POST","/admin/session",{"token":os.environ["ADMIN_SUPPORT_TOKEN"]},204)
assert request(support,"GET","/admin/accounts");request(support,"GET","/admin/products",want=403)
assert request(staff,"GET","/admin/session")["role"]=="admin"
ok("anonymous/catalog projections, customer/staff separation, cross-origin protection and support permissions")
addr=request(user,"POST","/me/addresses",{"label":"Nhà","contact":"Demo User","address":"123 đường mẫu","primary":True},201)
assert addr["primary"];request(user,"PATCH","/me/profile",{"display_name":"Demo Account","phone":"0900000000"})
request(guest,"PUT","/saved/moc",want=401);request(user,"PUT","/saved/moc",want=204);assert request(user,"GET","/saved")==["moc"]
ok("profile, reusable address and owner-scoped saved product")
org=request(user,"POST","/membership/businesses",{"name":"GRIP test studio"},201)
rq=request(user,"POST","/business/requests",{"business_id":org["id"],"request_type":"planning_help","summary":"Văn phòng mẫu","requirements":"Chỗ ngồi cho nhóm."},201)
path="/business/requests/"+rq["id"];admin="/admin"+path
request(guest,"GET",path,want=401)
request(staff,"POST",admin+"/consultation",{"channel":"async","notes":"internal operator note","outcome":"Hai ghế băng"})
r=request(staff,"POST",admin+"/proposal",{"summary":"Văn phòng nhỏ","items":[{"product_id":"moc","variant_id":"natural","quantity":1}],"notes":"private notes"})
q=request(staff,"POST",admin+"/quotation",{"proposal_id":r["proposals"][-1]["id"]})["quotations"][-1]
r=request(user,"GET",path);assert "notes" not in r["consultations"][0] and "notes" not in r["proposals"][0]
r=request(user,"POST",path+"/accept",{"quotation_id":q["id"]});assert r["handoff"]["order_id"] is None;assert not request(user,"GET","/orders")
ok("member-owned request, staff consultation, immutable proposal/quote, acceptance does not place order")
def option(c):return next(o for o in request(c,"GET","/checkout/options?zone=HCM")["options"] if o["id"]=="hcm-delivery")
def new_quote(c,items,extra=None):
    o=option(c);return request(c,"POST","/checkout/quote",{"items":items,"zone":"HCM","option_id":o["id"],"slot":o["slots"][0],**(extra or {})})
def checkout(c,items,extra=None,delivery_address="QA test address",observed_quotes=None):
    q=new_quote(c,items,extra);body={"items":items,"quote_id":q["id"],"customer_name":"QA Synthetic","phone":"0900000000","delivery_address":delivery_address,"payment_method":"cod"};key=str(uuid.uuid4())
    if q["snapshot"].get("handoff") and q["snapshot"]["handoff"]["revalidation_required"]: body["handoff_revalidation_accepted"]=True
    created=request(c,"POST","/orders",body,201,{"Idempotency-Key":key});again=request(c,"POST","/orders",body,200,{"Idempotency-Key":key});assert again["id"]==created["id"]
    request(c,"POST","/orders",{**body,"phone":"0900001111"},409,{"Idempotency-Key":key})
    if observed_quotes is not None:observed_quotes.append(q)
    return created
items=[{"product_id":"moc","variant_id":"natural","quantity":1},{"product_id":"moc","variant_id":"dark","quantity":1}]
# Use the existing owner's actual saved delivery address as the copied
# destination of this same existing primary Order; no extra placement.
saved_before=request(user,"GET","/me/addresses")
assert exact_snapshot_json(saved_before,[addr]) and addr["primary"]
observed=[]
order=checkout(user,items,delivery_address=addr["address"],observed_quotes=observed);assert len(order["items"])==2 and {x["variant_id"] for x in order["items"]}=={"natural","dark"}
od="/orders/"+order["id"];request(other,"GET",od,want=404);assert order["can_cancel"] and not order["can_return"]
# ORD-SNP-001: match the actual already accepted quote line projection to
# persisted purchase-time fields, plus the separate captured commercial
# per-line arithmetic. Do not invent a stored effective_line_amount field.
assert len(observed)==1
accepted=observed[0]["snapshot"]
projection_fields=("product_id","variant_id","sku","name","variant_label","pack","pack_details","quantity","unit_price_vnd")
by_key=lambda rows:{(x["product_id"],x["variant_id"]):x for x in rows}
quoted_lines=by_key(accepted["lines"]);stored_lines=by_key(order["items"])
commercial=accepted["commercial"];commercial_lines=by_key(commercial["lines"])
keys={("moc","natural"),("moc","dark")}
assert set(quoted_lines)==set(stored_lines)==set(commercial_lines)==keys
assert len(accepted["lines"])==len(order["items"])==len(commercial["lines"])==2
line_ids=set();regular=auto_sum=coupon_sum=payable_lines=0
for key in keys:
    quoted=quoted_lines[key];line=stored_lines[key];priced=commercial_lines[key]
    # The accepted quote JSON emits nullable pack_details explicitly. The
    # persisted Line DTO omits it only when the underlying Option is None.
    assert set(quoted)==set(projection_fields)
    projected={k:line[k] for k in projection_fields if k!="pack_details"}
    if quoted["pack_details"] is None:
        assert "pack_details" not in line
        projected["pack_details"]=None
    else:
        assert "pack_details" in line
        projected["pack_details"]=line["pack_details"]
    assert exact_snapshot_json(projected,quoted)
    assert line["name"] and line["variant_label"] and line["sku"] and line["quantity"]==1 and line["unit_price_vnd"]>0
    assert isinstance(line["line_id"],str) and str(uuid.UUID(line["line_id"]))==line["line_id"]
    line_ids.add(line["line_id"])
    assert priced["quantity"]==line["quantity"] and priced["base_unit_vnd"]==line["unit_price_vnd"]
    assert all(type(priced[k]) is int and priced[k]>=0 for k in ("base_unit_vnd","effective_unit_vnd","automatic_vnd","coupon_vnd"))
    assert priced["automatic_vnd"]==(priced["base_unit_vnd"]-priced["effective_unit_vnd"])*priced["quantity"]
    effective=priced["effective_unit_vnd"]*priced["quantity"]-priced["coupon_vnd"]
    assert effective>=0
    regular+=priced["base_unit_vnd"]*priced["quantity"];auto_sum+=priced["automatic_vnd"];coupon_sum+=priced["coupon_vnd"];payable_lines+=effective
assert len(line_ids)==2
assert (regular,auto_sum,coupon_sum)==(commercial["regular_merchandise_vnd"],commercial["automatic_discount_vnd"],commercial["coupon_discount_vnd"])
assert payable_lines==regular-auto_sum-coupon_sum
assert payable_lines+commercial["shipping_vnd"]-commercial["shipping_discount_vnd"]==commercial["total_vnd"]
assert commercial["total_vnd"]+accepted["assembly_vnd"]==accepted["total_vnd"]==order["total_vnd"]
assert exact_snapshot_json(order["checkout_snapshot"],{**accepted,"payment":{"method":"cod","status":"cash_on_delivery","attempt_id":None}})
placed_detail=request(user,"GET",od);placed_list=request(user,"GET","/orders")
placed_fulfillment=request(user,"GET",od+"/fulfillment");placed_receipt=request(user,"GET",od+"/receipt")
assert exact_snapshot_json(placed_detail,order) and exact_snapshot_json(placed_list,[order])
assert placed_receipt["kind"]=="order_confirmation" and placed_receipt["reference"]==order["code"] and placed_receipt["currency"]=="VND"
assert exact_snapshot_json(placed_receipt["items"],order["items"]) and exact_snapshot_json(placed_receipt["snapshot"],order["checkout_snapshot"]) and placed_receipt["total_vnd"]==order["total_vnd"]
ok("ORD-SNP-001 actual accepted two-variant line fields and separate commercial effective amounts, owned Order/list/receipt exact")
before=order["items"];request(user,"PATCH","/me/profile",{"display_name":"Changed","phone":"0900000999"})
assert_owned_order_snapshot(user,order)
ok("owned order purchase, buyer and delivery snapshot unchanged after profile edit")
# ORD-SNP-004: actual Account saved-delivery edit on the same owner must not
# rewrite the destination/fulfillment snapshot of the already placed Order.
assert order["delivery_address"]==addr["address"] and accepted["fulfillment"]["method"]=="delivery"
assert exact_snapshot_json(order["checkout_snapshot"]["fulfillment"],accepted["fulfillment"])
assert len(placed_fulfillment["groups"])==1
placed_group=placed_fulfillment["groups"][0]
assert (placed_group["service_id"],placed_group["method"],placed_group["slot"])==(accepted["fulfillment"]["id"],"delivery",accepted["fulfillment"]["slot"])
new_addr={k:addr[k] for k in ("label","contact","address","primary")}
new_addr["address"]="456 đường mẫu QA"
assert new_addr["address"]!=addr["address"]
changed=request(user,"PUT","/me/addresses/"+addr["id"],new_addr)
expected_address={**addr,"address":new_addr["address"]}
assert exact_snapshot_json(changed,expected_address) and exact_snapshot_json(request(user,"GET","/me/addresses"),[expected_address])
assert exact_snapshot_json(request(user,"GET",od),placed_detail)
assert exact_snapshot_json(request(user,"GET","/orders"),placed_list)
assert exact_snapshot_json(request(user,"GET",od+"/fulfillment"),placed_fulfillment)
assert exact_snapshot_json(request(user,"GET",od+"/receipt"),placed_receipt)
assert_owned_order_snapshot(user,order)
ok("ORD-SNP-004 actual same-owned saved delivery address edited after placement, historical destination and fulfillment/receipt/List exactly unchanged")
request(user,"POST",od+"/returns",{"line_id":before[0]["line_id"],"quantity":1,"reason":"Không phù hợp"},409)
for status in ["confirmed","shipping","delivered"]:request(staff,"PATCH","/admin"+od,{"status":status})
assert request(user,"GET",od)["can_return"] and not request(user,"GET",od)["can_cancel"]
request(user,"POST",od+"/cancel",want=409);ret=request(user,"POST",od+"/returns",{"line_id":before[0]["line_id"],"quantity":1,"reason":"Không phù hợp"},201)
request(user,"POST",od+"/returns",{"line_id":before[0]["line_id"],"quantity":1,"reason":"Trùng lặp"},409)
assert_owned_return_snapshot(user,ret,order,before[0],"requested");assert not request(other,"GET","/returns")
request(staff,"PATCH","/admin/returns/"+ret["id"],{"status":"approved"})
assert_owned_return_snapshot(user,ret,order,before[0],"approved")
ok("owned return requested and approved readback preserves original line and immutable request facts")
g=checkout(guest,[{"product_id":"noma","variant_id":"natural","quantity":1}])
# ORD-CAN-004 canonical post-cancellation refresh over the existing isolated
# guest COD fixture. Receipt stays historical; this is not a refund claim.
gpath="/orders/"+g["id"]
g_before=request(guest,"GET",gpath)
g_list_before=request(guest,"GET","/orders")
g_ful_before=request(guest,"GET",gpath+"/fulfillment")
g_receipt=request(guest,"GET",gpath+"/receipt")
assert exact_snapshot_json(g_before,g) and exact_snapshot_json(g_list_before,[g])
assert g_before["status"]=="pending" and g_before["can_cancel"] and not g_before["can_return"]
assert g_receipt["kind"]=="order_confirmation" and exact_snapshot_json(g_receipt["items"],g["items"])
assert exact_snapshot_json(g_receipt["snapshot"],g["checkout_snapshot"]) and g_receipt["total_vnd"]==g["total_vnd"]
assert g_before["payment_method"]=="cod" and len(g_ful_before["groups"])==1
g_cancelled=request(guest,"POST",gpath+"/cancel")
assert g_cancelled["status"]=="cancelled"
g_after=request(guest,"GET",gpath)
assert exact_snapshot_json(g_cancelled,g_after)
assert exact_snapshot_json(g_after,{**g_before,"status":"cancelled","can_cancel":False,"can_return":False})
assert exact_snapshot_json(request(guest,"GET","/orders"),[g_after])
g_ful_after=request(guest,"GET",gpath+"/fulfillment")
assert len(g_ful_after["groups"])==len(g_ful_before["groups"])
assert len(g_ful_after["history"])==len(g_ful_before["history"])+1
assert exact_snapshot_json(g_ful_after["history"][:-1],g_ful_before["history"])
assert g_ful_after["history"][-1]["status"]=="cancelled"
for prior,current in zip(g_ful_before["groups"],g_ful_after["groups"]):
    assert prior["status"]=="preparing" and current["status"]=="cancelled"
    assert current["version"]==prior["version"]+1 and current["reschedule_slots"]==[]
    assert len(current["events"])==len(prior["events"])+1
    assert exact_snapshot_json(current["events"][:-1],prior["events"])
    assert current["events"][-1]["event"]=="cancelled" and current["events"][-1]["slot"]==prior["slot"]
    assert exact_snapshot_json(current,{**prior,"status":"cancelled","version":prior["version"]+1,"reschedule_slots":[],"events":current["events"]})
assert exact_snapshot_json(request(guest,"GET",gpath+"/receipt"),g_receipt)
assert exact_snapshot_json(request(guest,"GET",gpath+"/fulfillment"),g_ful_after)
assert exact_snapshot_json(request(guest,"GET",gpath),g_after)
ok("ORD-CAN-004 actual canonical canceled Order/list/groups/history, actions ineligible and immutable COD receipt")
ok("variant-safe quote, inventory, idempotent placement, private immutable order, state gates, partial return scope")
r=request(user,"GET",path)
order2=checkout(user,[{"product_id":"moc","variant_id":"natural","quantity":1}],{"business_id":org["id"],"handoff_id":r["handoff"]["id"]})
assert request(user,"GET",path)["handoff"]["order_id"]==order2["id"]
ok("accepted B2B handoff repriced and consumed exactly once")
request(user,"DELETE","/auth/session",want=204);request(user,"GET","/me",want=401)
ok("logout and session invalidation")
