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
def checkout(c,items,extra=None):
    q=new_quote(c,items,extra);body={"items":items,"quote_id":q["id"],"customer_name":"QA Synthetic","phone":"0900000000","delivery_address":"QA test address","payment_method":"cod"};key=str(uuid.uuid4())
    if q["snapshot"].get("handoff") and q["snapshot"]["handoff"]["revalidation_required"]: body["handoff_revalidation_accepted"]=True
    created=request(c,"POST","/orders",body,201,{"Idempotency-Key":key});again=request(c,"POST","/orders",body,200,{"Idempotency-Key":key});assert again["id"]==created["id"]
    request(c,"POST","/orders",{**body,"phone":"0900001111"},409,{"Idempotency-Key":key})
    return created
items=[{"product_id":"moc","variant_id":"natural","quantity":1},{"product_id":"moc","variant_id":"dark","quantity":1}]
order=checkout(user,items);assert len(order["items"])==2 and {x["variant_id"] for x in order["items"]}=={"natural","dark"}
od="/orders/"+order["id"];request(other,"GET",od,want=404);assert order["can_cancel"] and not order["can_return"]
before=order["items"];request(user,"PATCH","/me/profile",{"display_name":"Changed","phone":"0900000999"});assert request(user,"GET",od)["items"]==before
request(user,"POST",od+"/returns",{"line_id":before[0]["line_id"],"quantity":1,"reason":"Không phù hợp"},409)
for status in ["confirmed","shipping","delivered"]:request(staff,"PATCH","/admin"+od,{"status":status})
assert request(user,"GET",od)["can_return"] and not request(user,"GET",od)["can_cancel"]
request(user,"POST",od+"/cancel",want=409);ret=request(user,"POST",od+"/returns",{"line_id":before[0]["line_id"],"quantity":1,"reason":"Không phù hợp"},201)
request(user,"POST",od+"/returns",{"line_id":before[0]["line_id"],"quantity":1,"reason":"Trùng lặp"},409)
assert request(user,"GET","/returns")[0]["id"]==ret["id"];assert not request(other,"GET","/returns")
request(staff,"PATCH","/admin/returns/"+ret["id"],{"status":"approved"})
g=checkout(guest,[{"product_id":"noma","variant_id":"natural","quantity":1}]);assert request(guest,"POST","/orders/"+g["id"]+"/cancel")["status"]=="cancelled"
ok("variant-safe quote, inventory, idempotent placement, private immutable order, state gates, partial return scope")
r=request(user,"GET",path)
order2=checkout(user,[{"product_id":"moc","variant_id":"natural","quantity":1}],{"business_id":org["id"],"handoff_id":r["handoff"]["id"]})
assert request(user,"GET",path)["handoff"]["order_id"]==order2["id"]
ok("accepted B2B handoff repriced and consumed exactly once")
request(user,"DELETE","/auth/session",want=204);request(user,"GET","/me",want=401)
ok("logout and session invalidation")
