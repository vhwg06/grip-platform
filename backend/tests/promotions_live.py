"""Ephemeral localhost Postgres/Redis/API integration, synthetic catalog only."""
import json, os, uuid, urllib.request, urllib.error, http.cookiejar
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
base=os.environ["GRIP_TEST_API"].rstrip("/")
assert base.startswith(("http://127.0.0.1:","http://localhost:")), "localhost fixture required"
def client():
    return urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def req(c,method,path,body=None,ok=(200,),key=None):
    h={"Accept":"application/json"}
    if key:h["Idempotency-Key"]=key
    if body is not None:h["Content-Type"]="application/json"
    r=urllib.request.Request(base+path,None if body is None else json.dumps(body).encode(),h,method=method)
    try:response=c.open(r,timeout=10)
    except urllib.error.HTTPError as e:response=e
    data=response.read()
    assert response.status in ok,(method,path,response.status,data[:300])
    return (response.status,json.loads(data) if data else None)
def get(c,path):return req(c,"GET",path)[1]
staff,support,anon=client(),client(),client()
promo="/admin/promotions"
req(anon,"GET",promo,ok=(401,))
for c,key in [(staff,"ADMIN_TOKEN"),(support,"ADMIN_SUPPORT_TOKEN")]:
    req(c,"POST","/admin/session",{"token":os.environ[key]},(204,))
req(support,"GET",promo,ok=(403,))
automatic={"name":"Mẫu tự động","kind":"automatic","effect":"percent","value":10,"apply_to":"products","target_ids":["moc"]}
coupon={"name":"Mã thử","kind":"coupon","code":" hello ","effect":"fixed","value":100000,"apply_to":"all","usage_limit":1}
def create(x):
    out=req(staff,"POST",promo,x)[1];assert not out["active"];return out["id"]
def toggle(pid,operation):return req(staff,"POST",promo+"/"+pid+"/"+operation)[1]
a=create(automatic);p=create(coupon)

# Promotions SRS §§3/5/6/7/8/9/16 and Admin read-first detail UX §9.
# Only the existing successful operator reads IDs created by this fixture.
class OwnedPromoNoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None
owned_promo_base=urllib.parse.urlsplit(base)
assert owned_promo_base.scheme=="http" and owned_promo_base.hostname in ("127.0.0.1","localhost")
assert owned_promo_base.path=="/api/v1" and owned_promo_base.port is not None
assert owned_promo_base.username is None and owned_promo_base.password is None and not owned_promo_base.query and not owned_promo_base.fragment
owned_promo_ids={a,p}
owned_promo_jar=next(h.cookiejar for h in staff.handlers if isinstance(h,urllib.request.HTTPCookieProcessor))
owned_promo_client=urllib.request.build_opener(urllib.request.ProxyHandler({}),OwnedPromoNoRedirect(),urllib.request.HTTPCookieProcessor(owned_promo_jar))
def owned_promo_get(pid):
    assert pid in owned_promo_ids,"unexpected own Promotion fixture identity"
    try:
        q=urllib.request.Request(base+promo+"/"+pid,method="GET",headers={"Accept":"application/json"})
        with owned_promo_client.open(q,timeout=10) as response:
            assert response.status==200 and response.headers.get_content_type()=="application/json","own Promotion detail was not successful JSON"
            payload=response.read(65537)
            assert len(payload)<=65536,"own Promotion detail exceeded the response cap"
        return json.loads(payload)
    except (urllib.error.URLError,OSError,ValueError):
        raise AssertionError("own Promotion detail read or JSON decoding failed") from None
def owned_promo_equal(actual,expected):
    if type(actual) is not type(expected):return False
    if isinstance(actual,dict):
        return actual.keys()==expected.keys() and all(owned_promo_equal(actual[k],expected[k]) for k in actual)
    if isinstance(actual,list):
        return len(actual)==len(expected) and all(owned_promo_equal(a,b) for a,b in zip(actual,expected))
    return actual==expected
def owned_promo_expected(pid,config,active,code=None,minimum=0,used=0):
    return {"id":pid,"name":config["name"],"kind":config["kind"],"code":code,
        "effect":config["effect"],"value":config.get("value",0),"apply_to":config["apply_to"],
        "target_ids":config.get("target_ids",[]),"minimum_vnd":minimum,
        "usage_limit":config.get("usage_limit"),"usage_count":used,"active":active,
        "valid_from":None,"valid_until":None}
def assert_owned_promo(expected):
    actual=owned_promo_get(expected["id"])
    assert isinstance(actual,dict),"own Promotion detail shape mismatch"
    for field,value in expected.items():
        assert field in actual and owned_promo_equal(actual[field],value),"own Promotion detail field mismatch: "+field

assert_owned_promo(owned_promo_expected(a,automatic,False))
assert_owned_promo(owned_promo_expected(p,coupon,False,code="HELLO"))
req(staff,"POST",promo,coupon,(409,));req(staff,"POST",promo,{**automatic,"target_ids":["unlisted"]},(422,))
assert req(staff,"PUT",promo+"/"+p,{**coupon,"minimum_vnd":1000})[1]["code"]=="HELLO"
assert_owned_promo(owned_promo_expected(p,coupon,False,code="HELLO",minimum=1000))
for pid in (a,p):assert toggle(pid,"activate")["active"]
req(staff,"PUT",promo+"/"+a,automatic,(409,))
assert_owned_promo(owned_promo_expected(a,automatic,True))
assert_owned_promo(owned_promo_expected(p,coupon,True,code="HELLO",minimum=1000))
items=[{"product_id":"moc","variant_id":"natural","quantity":1},{"product_id":"noma","variant_id":"natural","quantity":1}]
def preview(code=None,items=items):return req(anon,"POST","/promotions/quote",{"items":items,"coupon_code":code})[1]
plain=preview();q=preview("hello");assert q["shipping_pending"] and q["coupon_error"] is None and q["coupon_discount_vnd"]==100000
assert q["automatic_discount_vnd"]==q["lines"][0]["base_unit_vnd"]//10 and q["lines"][1]["automatic"] is None
assert q["total_vnd"]==plain["total_vnd"]-100000 and sum(l["coupon_vnd"] for l in q["lines"])==100000
assert get(staff,promo+"/"+p)["usage_count"]==0
cards=req(anon,"POST","/promotions/catalog-prices",{"items":items})[1]["lines"]
assert len(cards)==2 and cards[0]["effective_unit_vnd"]==q["lines"][0]["effective_unit_vnd"] and all("HELLO" not in json.dumps(l) for l in cards)
print("PASS staff role, validation, nonmutable active promo, scoped automatic, normalized coupon, per-line allocation, independent catalog projection")
def draft(c,code):
    service=next(o for o in get(c,"/checkout/options?zone=HCM")["options"] if o["id"]=="hcm-delivery")
    return req(c,"POST","/checkout/quote",{"items":items,"zone":"HCM","option_id":service["id"],"slot":service["slots"][0],"coupon_code":code})[1]
def order(c,quote,key,ok):
    return req(c,"POST","/orders",{"items":items,"quote_id":quote["id"],"customer_name":"Test Shopper","phone":"0900000000","delivery_address":"Địa chỉ mô phỏng","payment_method":"cod"},ok,key)
# A changed price between preview and commitment may not redeem or write an order.
g1,g2=client(),client()
stale=draft(g1,"hello")
toggle(a,"deactivate")
order(g1,stale,str(uuid.uuid4()),(409,));assert get(staff,promo+"/"+p)["usage_count"]==0
toggle(a,"activate")
# The single remaining redemption belongs to exactly one order, even with two quotes.
g=[g1,g2];quotes=[draft(c,"HELLO") for c in g];keys=[str(uuid.uuid4()) for c in g]
with ThreadPoolExecutor(max_workers=2) as ex:
    outcomes=list(ex.map(lambda i:order(g[i],quotes[i],keys[i],(201,409)),(0,1)))
assert sorted(s for s,_ in outcomes)==[201,409],outcomes
w=next(i for i,x in enumerate(outcomes) if x[0]==201)
created=outcomes[w][1];assert order(g[w],quotes[w],keys[w],(200,))[1]["id"]==created["id"]
assert get(staff,promo+"/"+p)["usage_count"]==1 and preview("HELLO")["coupon_error"]=="USAGE_LIMIT_REACHED"
assert len(get(g[1-w],"/orders"))==0
# Mutating today's price configuration cannot mutate a placed order's snapshot.
historical=get(g[w],"/orders/"+created["id"])
toggle(a,"deactivate");req(staff,"PUT",promo+"/"+a,{**automatic,"value":25});toggle(a,"activate")
after=get(g[w],"/orders/"+created["id"]);assert historical["checkout_snapshot"]==after["checkout_snapshot"] and created["total_vnd"]==after["total_vnd"]
assert after["checkout_snapshot"]["commercial"]["coupon"]["code"]=="HELLO"
assert_owned_promo(owned_promo_expected(a,{**automatic,"value":25},True))
assert_owned_promo(owned_promo_expected(p,coupon,True,code="HELLO",minimum=1000,used=1))
print("PASS authoritative checkout revalidation and failed rollback, two concurrent buyers/one redemption, idempotent replay, preserved historical line/coupon evidence")
free=create({"name":"Miễn vận chuyển","kind":"coupon","code":"SHIP","effect":"free_shipping","apply_to":"all"})
toggle(free,"activate");value=draft(client(),"ship")["snapshot"]["commercial"];assert value["shipping_vnd"]>0 and value["shipping_discount_vnd"]==value["shipping_vnd"] and value["coupon_discount_vnd"]==0
owned_promo_ids.add(free)
assert_owned_promo(owned_promo_expected(free,{"name":"Miễn vận chuyển","kind":"coupon","effect":"free_shipping","apply_to":"all"},True,code="SHIP"))
print("PASS own Promotion detail: normalized rule fields, inactive edits, activation, unchanged rejected edit, current value and usage, free shipping defaults.",flush=True)
print("PASS free shipping uses the accepted service fee only")
