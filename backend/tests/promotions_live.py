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

# Regular Catalog prices must stay separate from effective promotions.
# Only bounded public GETs of the existing seed fixture, no additional quote.
class RegularCatalogNoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return None
regular_catalog_paths=("/catalog/products?page=1&limit=100","/catalog/products/moc")
regular_catalog_client=urllib.request.build_opener(urllib.request.ProxyHandler({}),RegularCatalogNoRedirect())
def regular_catalog_read(path):
    import urllib.parse
    assert path in regular_catalog_paths,"unexpected public Catalog fixture path"
    try:
        parts=urllib.parse.urlsplit(base)
        loopback=(parts.scheme=="http" and parts.hostname in ("127.0.0.1","localhost")
                  and parts.username is None and parts.password is None
                  and parts.port is not None and 1<=parts.port<=65535
                  and parts.path=="/api/v1" and not parts.query and not parts.fragment)
    except ValueError:
        loopback=False
    assert loopback,"regular Catalog read requires exact loopback API base"
    url=base+path
    try:
        request=urllib.request.Request(url,method="GET",headers={"Accept":"application/json"})
        with regular_catalog_client.open(request,timeout=10) as response:
            status=response.status
            same_target=response.geturl()==url
            payload=response.read(131073)
    except urllib.error.HTTPError as exc:
        status=exc.code
        exc.close()
        raise AssertionError("regular Catalog read HTTP status "+str(status)) from None
    except (urllib.error.URLError,OSError,ValueError):
        raise AssertionError("regular Catalog read failed") from None
    assert status==200 and same_target,"regular Catalog read unexpected response"
    assert len(payload)<=131072,"regular Catalog read exceeds bounded fixture response"
    try: result=json.loads(payload)
    except (ValueError,UnicodeError):
        raise AssertionError("regular Catalog read invalid JSON") from None
    assert isinstance(result,dict),"regular Catalog read invalid shape"
    return result

def regular_catalog_snapshot():
    expected={"moc":3190000,"noma":2480000,"cella":3190000}
    listed=regular_catalog_read(regular_catalog_paths[0])
    assert type(listed.get("total")) is int and listed["total"]==3 and listed.get("has_more") is False,"regular Catalog fixture count or paging mismatch"
    assert isinstance(listed.get("items"),list) and len(listed["items"])==3 and all(isinstance(x,dict) for x in listed["items"]),"regular Catalog fixture list shape mismatch"
    models={row.get("id"):row for row in listed["items"]}
    assert len(models)==3 and set(models)==set(expected),"regular Catalog seed identities missing or duplicated"
    model_facts={}
    for pid,price in expected.items():
        row=models[pid]
        assert row.get("slug")==pid and row.get("default_variant_id")=="natural" and type(row.get("variant_count")) is int and row["variant_count"]==2,"regular Catalog fixture model identity/default/Variant count mismatch"
        assert type(row.get("price_vnd")) is int and row["price_vnd"]==price,"Catalog regular list price changed or fixture price differs"
        model_facts[pid]=(row["slug"],row["default_variant_id"],row["variant_count"],row["price_vnd"])
    detail=regular_catalog_read(regular_catalog_paths[1])
    model=detail.get("model")
    assert isinstance(model,dict) and model.get("id")=="moc","regular Catalog typed model fixture missing"
    assert (model.get("slug"),model.get("default_variant_id"),model.get("variant_count"),model.get("price_vnd"))==model_facts["moc"],"Catalog regular detail model differs from list"
    assert isinstance(detail.get("variants"),list) and len(detail["variants"])==2 and all(isinstance(x,dict) for x in detail["variants"]),"regular Catalog fixture detail Variant count mismatch"
    variants={row.get("id"):row for row in detail["variants"]}
    assert len(variants)==2 and set(variants)=={"natural","dark"},"regular Catalog detail Variant identities mismatch"
    selection_facts={}
    for vid,sku in (("natural","MOC-NATURAL"),("dark","MOC-DARK")):
        variant=variants[vid]
        assert variant.get("sku")==sku and type(variant.get("price_vnd")) is int and variant["price_vnd"]==expected["moc"],"regular Catalog detail SKU or regular Variant price mismatch"
        selection_facts[vid]=(variant["sku"],variant["price_vnd"])
    return model_facts,selection_facts

regular_catalog_before=regular_catalog_snapshot()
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
assert regular_catalog_snapshot()==regular_catalog_before,"active automatic promotion rewrote regular Catalog price/identity"
# Reuse the existing observed automatic card quote, not a new POST.
regular_catalog_cards={(row["product_id"],row["variant_id"]):row for row in cards}
assert set(regular_catalog_cards)=={("moc","natural"),("noma","natural")},"automatic card fixture selection mismatch"
regular_catalog_moc=regular_catalog_cards[("moc","natural")]
regular_catalog_noma=regular_catalog_cards[("noma","natural")]
regular_catalog_models,regular_catalog_variants=regular_catalog_before
assert all(type(row.get(key)) is int for row in (regular_catalog_moc,regular_catalog_noma) for key in ("base_unit_vnd","effective_unit_vnd")),"observed card prices must be integral VND"
assert regular_catalog_moc.get("base_unit_vnd")==regular_catalog_variants["natural"][1] and regular_catalog_moc.get("effective_unit_vnd")==2871000 and isinstance(regular_catalog_moc.get("automatic"),dict),"targeted automatic card projection differs from observed regular price/10 percent offer"
assert regular_catalog_noma.get("base_unit_vnd")==regular_catalog_models["noma"][3] and regular_catalog_noma.get("effective_unit_vnd")==2480000 and regular_catalog_noma.get("automatic") is None,"unaffected model card projection differs from observed regular price"
print("PASS staff role, validation, nonmutable active promo, scoped automatic, normalized coupon, per-line allocation, independent catalog projection")
def draft(c,code):
    service=next(o for o in get(c,"/checkout/options?zone=HCM")["options"] if o["id"]=="hcm-delivery")
    return req(c,"POST","/checkout/quote",{"items":items,"zone":"HCM","option_id":service["id"],"slot":service["slots"][0],"coupon_code":code})[1]
def order(c,quote,key,ok):
    return req(c,"POST","/orders",{"items":items,"quote_id":quote["id"],"customer_name":"Test Shopper","phone":"0900000000","delivery_address":"Địa chỉ mô phỏng","payment_method":"cod"},ok,key)
# A changed price between preview and commitment may not redeem or write an order.
g1,g2=client(),client()
# ORD-PLC-002: the stale quote may not create any visible Order for either
# existing isolated owner, even before the later concurrent redemption.
initial_histories=[get(g1,"/orders"),get(g2,"/orders")]
assert initial_histories==[[],[]]
stale=draft(g1,"hello")
toggle(a,"deactivate")
assert regular_catalog_snapshot()==regular_catalog_before,"deactivated automatic promotion rewrote regular Catalog price/identity"
order(g1,stale,str(uuid.uuid4()),(409,));assert get(staff,promo+"/"+p)["usage_count"]==0
assert [get(g1,"/orders"),get(g2,"/orders")]==initial_histories
toggle(a,"activate")
# The single remaining redemption belongs to exactly one order, even with two quotes.
g=[g1,g2];quotes=[draft(c,"HELLO") for c in g];keys=[str(uuid.uuid4()) for c in g]
race_before=[get(c,"/orders") for c in g];assert race_before==initial_histories
with ThreadPoolExecutor(max_workers=2) as ex:
    outcomes=list(ex.map(lambda i:order(g[i],quotes[i],keys[i],(201,409)),(0,1)))
assert sorted(s for s,_ in outcomes)==[201,409],outcomes
w=next(i for i,x in enumerate(outcomes) if x[0]==201)
created=outcomes[w][1]
race_after=[get(c,"/orders") for c in g]
assert race_after[w]==[created] and race_after[1-w]==race_before[1-w]==[]
replayed=order(g[w],quotes[w],keys[w],(200,))[1];assert replayed["id"]==created["id"]
assert replayed==created and [get(c,"/orders") for c in g]==race_after
assert get(staff,promo+"/"+p)["usage_count"]==1 and preview("HELLO")["coupon_error"]=="USAGE_LIMIT_REACHED"
assert len(get(g[1-w],"/orders"))==0
print("PASS ORD-PLC-002 actual stale409 and concurrent losing owner expose no partial Order; sole winner exactly one and replay no duplicate",flush=True)
# ORD-SNP-003: reconcile the winning accepted HELLO quote with its actual
# placed purchase-time commercial/payment projection, not today's price.
accepted=quotes[w]["snapshot"]
commercial=accepted["commercial"]
assert accepted["total_vnd"]==commercial["total_vnd"]==5331000
assert commercial["regular_merchandise_vnd"]==5670000 and commercial["automatic_discount_vnd"]==319000
assert commercial["coupon_discount_vnd"]==100000 and commercial["shipping_vnd"]==80000 and commercial["shipping_discount_vnd"]==0
assert commercial["coupon"]["id"]==p and commercial["coupon"]["code"]=="HELLO" and commercial["coupon_error"] is None
assert accepted["fulfillment"]["id"]=="hcm-delivery" and accepted["fulfillment"]["method"]=="delivery" and accepted["fulfillment"]["fee_vnd"]==commercial["shipping_vnd"]
assert accepted["assembly_vnd"]==0 and accepted["assembly_lines"]==[]
expected_bases={("moc","natural"):3190000,("noma","natural"):2480000}
lines=commercial["lines"];assert len(lines)==2
seen=set();regular=auto_sum=coupon_sum=effective=0
for line in lines:
    pair=(line["product_id"],line["variant_id"]);assert pair in expected_bases and pair not in seen;seen.add(pair)
    assert type(line["quantity"]) is int and line["quantity"]==1
    assert all(type(line[k]) is int and line[k]>=0 for k in ("base_unit_vnd","effective_unit_vnd","automatic_vnd","coupon_vnd"))
    assert line["base_unit_vnd"]==expected_bases[pair]
    assert line["automatic_vnd"]==(line["base_unit_vnd"]-line["effective_unit_vnd"])*line["quantity"]
    assert line["automatic_vnd"]==(319000 if pair[0]=="moc" else 0)
    assert line["coupon_vnd"]<=line["effective_unit_vnd"]*line["quantity"]
    regular+=line["base_unit_vnd"]*line["quantity"];auto_sum+=line["automatic_vnd"];effective+=line["effective_unit_vnd"]*line["quantity"];coupon_sum+=line["coupon_vnd"]
assert seen==set(expected_bases)
assert (regular,auto_sum,coupon_sum)==(commercial["regular_merchandise_vnd"],commercial["automatic_discount_vnd"],commercial["coupon_discount_vnd"])
assert effective==regular-auto_sum
assert effective-coupon_sum+commercial["shipping_vnd"]-commercial["shipping_discount_vnd"]==accepted["total_vnd"]
payment={"method":"cod","status":"cash_on_delivery","attempt_id":None}
assert created["checkout_snapshot"]=={**accepted,"payment":payment}
assert created["total_vnd"]==accepted["total_vnd"] and created["payment_method"]=="cod"
# Mutating today's price configuration cannot mutate a placed order's snapshot.
historical=get(g[w],"/orders/"+created["id"])
assert historical==created and get(g[w],"/orders")==[historical]
receipt=get(g[w],"/orders/"+created["id"]+"/receipt")
assert receipt["kind"]=="order_confirmation" and receipt["reference"]==created["code"] and receipt["currency"]=="VND"
assert receipt["items"]==created["items"] and receipt["snapshot"]==created["checkout_snapshot"] and receipt["total_vnd"]==created["total_vnd"]
toggle(a,"deactivate");req(staff,"PUT",promo+"/"+a,{**automatic,"value":25});toggle(a,"activate")
assert regular_catalog_snapshot()==regular_catalog_before,"edited/reactivated automatic promotion rewrote regular Catalog price/identity"
after=get(g[w],"/orders/"+created["id"]);assert historical["checkout_snapshot"]==after["checkout_snapshot"] and created["total_vnd"]==after["total_vnd"]
assert after["checkout_snapshot"]["commercial"]["coupon"]["code"]=="HELLO"
assert after==historical and get(g[w],"/orders")==[historical] and get(g[1-w],"/orders")==race_before[1-w]
assert get(g[w],"/orders/"+created["id"]+"/receipt")==receipt
print("PASS ORD-SNP-003 exact accepted HELLO line/discount/service/payable and COD payment snapshot, immutable owned detail/list/receipt after actual promo rule change",flush=True)
assert_owned_promo(owned_promo_expected(a,{**automatic,"value":25},True))
assert_owned_promo(owned_promo_expected(p,coupon,True,code="HELLO",minimum=1000,used=1))
print("PASS authoritative checkout revalidation and failed rollback, two concurrent buyers/one redemption, idempotent replay, preserved historical line/coupon evidence")
def assert_ship_quote_arithmetic(quote,free_id,base_prices):
    # Reconcile only the already returned accepted SHIP checkout snapshot.
    assert isinstance(quote,dict) and isinstance(quote.get("snapshot"),dict),"missing existing SHIP checkout quote snapshot"
    snap=quote["snapshot"]
    assert isinstance(snap.get("commercial"),dict) and isinstance(snap.get("fulfillment"),dict),"missing SHIP commercial or delivery projection"
    commercial=snap["commercial"]; fulfillment=snap["fulfillment"]
    fields=("regular_merchandise_vnd","automatic_discount_vnd","coupon_discount_vnd","shipping_vnd","shipping_discount_vnd","total_vnd")
    assert all(type(commercial.get(k)) is int and commercial[k]>=0 for k in fields),"SHIP commercial money fields must be nonnegative integral VND"
    gross=commercial["shipping_vnd"]; discount=commercial["shipping_discount_vnd"]
    assert gross>0 and discount==gross and commercial["coupon_discount_vnd"]==0,"SHIP must reduce only the positive selected shipping fee"
    assert fulfillment.get("id")=="hcm-delivery" and fulfillment.get("zone")=="HCM" and fulfillment.get("method")=="delivery" and type(fulfillment.get("fee_vnd")) is int and fulfillment["fee_vnd"]==gross,"SHIP fee differs from the selected delivery service"
    coupon=commercial.get("coupon")
    assert isinstance(free_id,str) and free_id and isinstance(coupon,dict) and coupon.get("id")==free_id and coupon.get("code")=="SHIP" and coupon.get("effect")=="free_shipping" and "coupon_error" in commercial and commercial["coupon_error"] is None,"missing exact normalized accepted SHIP coupon evidence"
    expected={("moc","natural"),("noma","natural")}
    assert isinstance(base_prices,dict) and set(base_prices)==expected and all(type(v) is int and v>0 for v in base_prices.values()),"missing earlier exact regular price fixture"
    lines=commercial.get("lines")
    assert isinstance(lines,list) and len(lines)==2,"expected two existing SHIP line selections"
    seen=set(); regular=automatic=effective=0
    for line in lines:
        assert isinstance(line,dict) and isinstance(line.get("product_id"),str) and isinstance(line.get("variant_id"),str),"missing SHIP commercial line identity"
        key=(line["product_id"],line["variant_id"])
        assert key in expected and key not in seen and type(line.get("quantity")) is int and line["quantity"]==1,"SHIP line differs from existing selection and quantity fixture"
        seen.add(key)
        money_fields=("base_unit_vnd","effective_unit_vnd","automatic_vnd","coupon_vnd")
        assert all(type(line.get(k)) is int and line[k]>=0 for k in money_fields),"SHIP line money fields must be nonnegative integral VND"
        base=line["base_unit_vnd"]; net=line["effective_unit_vnd"]; qty=line["quantity"]
        assert base==base_prices[key] and net<=base and line["automatic_vnd"]==(base-net)*qty and line["coupon_vnd"]==0,"SHIP line base, effective or discount arithmetic differs"
        assert (line["automatic_vnd"]>0 if key==("moc","natural") else line["automatic_vnd"]==0),"SHIP must preserve the existing targeted automatic offer and unaffected control"
        regular+=base*qty; automatic+=line["automatic_vnd"]; effective+=net*qty
    assert seen==expected and commercial["regular_merchandise_vnd"]==regular and commercial["automatic_discount_vnd"]==automatic and regular-automatic==effective,"SHIP aggregate merchandise amounts do not reconcile"
    payable=regular-automatic+gross-discount
    assert commercial["total_vnd"]==payable==effective,"SHIP commercial payable must deduct the service fee exactly once"
    assert type(snap.get("assembly_vnd")) is int and snap["assembly_vnd"]==0 and isinstance(snap.get("assembly_lines"),list) and not snap["assembly_lines"],"unexpected assembly charge or selection in existing SHIP quote"
    assert type(snap.get("total_vnd")) is int and snap["total_vnd"]==payable,"accepted SHIP payable differs from reconciled commercial amount"

free=create({"name":"Miễn vận chuyển","kind":"coupon","code":"SHIP","effect":"free_shipping","apply_to":"all"})
toggle(free,"activate");ship_quote=draft(client(),"ship");value=ship_quote["snapshot"]["commercial"];assert value["shipping_vnd"]>0 and value["shipping_discount_vnd"]==value["shipping_vnd"] and value["coupon_discount_vnd"]==0
assert_ship_quote_arithmetic(ship_quote,free,{("moc","natural"):regular_catalog_moc["base_unit_vnd"],("noma","natural"):regular_catalog_noma["base_unit_vnd"]})
owned_promo_ids.add(free)
assert_owned_promo(owned_promo_expected(free,{"name":"Miễn vận chuyển","kind":"coupon","effect":"free_shipping","apply_to":"all"},True,code="SHIP"))
print("PASS own Promotion detail: normalized rule fields, inactive edits, activation, unchanged rejected edit, current value and usage, free shipping defaults.",flush=True)
print("PASS free shipping uses the accepted service fee only")
print("PASS existing accepted SHIP quote reconciles exact two merchandise lines, selected delivery discount and payable once")
print("PASS regular Catalog list/detail price and identity invariant before activation, active 10 percent, deactivation and edited/reactivated 25 percent configuration; distinct observed 10 percent automatic card price with unaffected model control; no 25 percent effective-price claim")
