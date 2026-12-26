"""Catalog residual canonical semantics. Synthetic localhost only, ordinary staff HTTP API.
MODEL016 impossible Given is NOT fabricated: verify guards, defensive projection via Rust unit.
"""
import os, uuid, json, urllib.request, urllib.error, http.cookiejar
base=os.environ["GRIP_TEST_API"].rstrip("/")
assert base.startswith(("http://127.0.0.1:", "http://localhost:"))
def client():return urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
staff,anon=client(),client()
def req(method,path,data=None,want=200,ctx=staff):
 q=urllib.request.Request(base+path,None if data is None else json.dumps(data).encode(),{"Content-Type":"application/json"},method=method)
 try:r=ctx.open(q,timeout=15)
 except urllib.error.HTTPError as e:r=e
 b=r.read();assert r.status==want,(method,path,r.status,b[:350],want)
 return json.loads(b) if b else None
req("POST","/admin/session",{"token":os.environ["ADMIN_TOKEN"]},204)
key=uuid.uuid4().hex[:10]
cat=req("POST","/admin/references",{"kind":"category","code":"catalog-res-"+key,"name":"Residual "+key})
def payload(pid,category=cat["name"],**kwargs):
 return {"id":pid,"name":"Residual "+pid,"slug":pid,"category":category,"description":"","stock":0,"price_vnd":0,"status":"draft","variants":[],**kwargs}
def current(pid):return next(x for x in req("GET","/admin/products") if x["id"]==pid)
pid="blank-"+key; path="/admin/products/"+pid
draft=payload(pid,name="")
assert req("POST","/admin/products",{**draft,"slug":None},422)["error"]=="INVALID_PRODUCT_SLUG"
created=req("POST","/admin/products",draft,201);assert created["name"]=="" and created["slug"]==pid
cat=req("PUT","/admin/references/"+cat["id"],{**cat,"active":False})
rd=req("GET",path+"/readiness")
required={"MISSING_NAME","INVALID_CATEGORY","MISSING_PRIMARY_MEDIA","NO_SALE_READY_VARIANT"}
assert not rd["ready"] and required<={x["code"] for x in rd["blockers"]}
assert rd["passed_count"]+len(rd["blockers"])==rd["total_count"]
assert all(set(x)=={"code","scope","target_id","section","field","message"} for x in rd["blockers"])
assert req("GET","/admin/readiness/products")[pid]==rd
before=current(pid)
error=req("PUT",path,{**draft,"status":"published","revision":created["revision"]},422)
assert error["error"]=="PRODUCT_NOT_PUBLISHABLE" and error["readiness"]==rd and error["issues"]==rd["blockers"]
assert current(pid)==before;req("GET","/catalog/products/"+pid,want=404,ctx=anon)
assert req("POST","/admin/products",payload("inactive-"+key),422)["error"]=="CATEGORY_INACTIVE"
req("PUT","/admin/references/"+cat["id"],{**cat,"active":True})
print("PASS MODEL007 legitimate private Draft, category deactivation, full structured readiness and transactional rejection")
# Legacy explicit invalid default creation must reject, leaving no persisted model.
legacy=payload("legacy-"+key,variants=[{"id":"zero","label":"Zero","sku":"ZERO-"+key,"price_vnd":0,"stock":0}],default_variant_id="zero")
assert req("POST","/admin/products",legacy,409)["error"]=="DEFAULT_VARIANT_NOT_SALE_READY"
assert not any(x["id"]==legacy["id"] for x in req("GET","/admin/products"))
legacy["variants"][0]["price_vnd"]=100000
old=req("POST","/admin/products",legacy,201)
bad={**legacy,"revision":old["revision"],"variants":[{**legacy["variants"][0],"price_vnd":0}]}
assert req("PUT","/admin/products/"+legacy["id"],bad,409)["error"]=="DEFAULT_VARIANT_NOT_SALE_READY"
assert current(legacy["id"])==old
# Typed same-model variants and media. No direct DB mutation or unsellable Default fixture.
a,b="media-a-"+key,"media-b-"+key;pa,pb="/admin/products/"+a,"/admin/products/"+b
req("POST","/admin/products",payload(a),201);req("POST","/admin/products",payload(b),201)
definition=req("POST","/admin/references",{"kind":"definition","code":"media-dim-"+key,"name":"Media dimension "+key,"value_kind":"text"})
ds=req("PUT",pa+"/dimensions",{"revision":0,"dimensions":[{"definition_id":definition["id"],"role":"other","values":["One","Two","Three"]}]})
pre=req("POST",pa+"/combinations/preview",{})
out=req("POST",pa+"/combinations/generate",{"revision":pre["revision"],"selected":[x["selection"] for x in pre["rows"]]})
v1,v2,v3=[x["variant_id"] for x in out["results"]]
rev=out["revision"]
sale={"revision":rev,"price_vnd":100000,"stock":1,"active":True,"default_variant_id":v1}
vp=pa+"/typed-variants/"+v1
assert req("PUT",vp,{**sale,"price_vnd":0},409)["error"]=="DEFAULT_VARIANT_NOT_SALE_READY"
saved=req("PUT",vp,sale);r=saved["revision"]
snap=req("GET",pa+"/typed-variants")
assert req("PUT",vp,{"revision":r,"price_vnd":0,"stock":1,"active":True},409)["error"]=="DEFAULT_VARIANT_NOT_SALE_READY"
assert req("GET",pa+"/typed-variants")==snap
assert req("PUT",vp,{"revision":r,"price_vnd":100000,"stock":1,"active":False},409)["error"]=="DEFAULT_VARIANT_NOT_SALE_READY"
assert req("GET",pa+"/typed-variants")==snap
print("PASS MODEL016 preventive default guards on typed and legacy Draft create/update; exact invalid Given remains contradictory")
def photo(ident,primary=False):return {"id":ident,"path":"/assets/storefront/21a9cbcb40e42432.webp","alt":ident,"primary_image":primary}
own1,own2,foreign=[name+"-"+key for name in ["own1","own2","foreign"]]
gallery=req("PUT",pa+"/gallery",{"revision":0,"media":[photo(own1,True),photo(own2)]})
req("PUT",pb+"/gallery",{"revision":0,"media":[photo(foreign,True)]})
def img(mid,primary=False):return {"media_id":mid,"primary_image":primary}
# Existing second row image must stay unchanged after refused assignment.
seed=req("PUT",pa+"/typed-variants/"+v2+"/gallery",{"revision":gallery["revision"],"images":[img(own2,True)]})
def assignments(vid):return req("GET",pa+"/typed-variants/"+vid+"/gallery")
old_second=assignments(v2)["images"]
command={"revision":seed["revision"],"items":[{"variant_id":v1,"images":[img(own2),img(own1,True)]},{"variant_id":v2,"images":[img(foreign,True)]},{"variant_id":v3,"images":[img(own1),img(own2,True)]}]}
bulk=pa+"/typed-variants/bulk-media"
req("POST",bulk,command,401,anon)
result=req("POST",bulk,command)
assert [(x["variant_id"],x["status"]) for x in result["results"]]==[(v1,"updated"),(v2,"failed"),(v3,"updated")]
assert result["results"][1]["error"]=="INVALID_VARIANT_MEDIA_ASSIGNMENT"
assert result["revision"]==seed["revision"]+1
assert assignments(v1)["images"]==command["items"][0]["images"]
assert assignments(v2)["images"]==old_second
assert assignments(v3)["images"]==command["items"][2]["images"]
assert req("POST",bulk,command,409)["error"]=="STALE_PRODUCT_MODEL"
assert assignments(v1)["images"]==command["items"][0]["images"]
print("PASS BULK005 one versioned valid/foreign/valid semantic batch, ordering, unaffected rejected row, stale rollback and anonymous denial")

