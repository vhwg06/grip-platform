"""Catalog residual canonical semantics. Synthetic localhost only, ordinary staff HTTP API.
MODEL016 impossible Given is NOT fabricated: verify guards, defensive projection via Rust unit.
"""
import os, uuid, json, urllib.request, urllib.error, urllib.parse, http.cookiejar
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

# SRS §8/9/16/23, BR-011/014, BULK005: read only the existing
# operator-owned model and its three Variant projections across the batch.
class BulkReadNoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs):
  return None
bulk_read_base=urllib.parse.urlsplit(base)
assert bulk_read_base.scheme=="http" and bulk_read_base.hostname in ("127.0.0.1","localhost")
assert bulk_read_base.path=="/api/v1" and bulk_read_base.port is not None
assert bulk_read_base.username is None and bulk_read_base.password is None and not bulk_read_base.query and not bulk_read_base.fragment
operator_jar=next(h.cookiejar for h in staff.handlers if isinstance(h,urllib.request.HTTPCookieProcessor))
bulk_read_client=urllib.request.build_opener(urllib.request.ProxyHandler({}),BulkReadNoRedirect(),urllib.request.HTTPCookieProcessor(operator_jar))
own_variant_gallery_paths={vid:pa+"/typed-variants/"+vid+"/gallery" for vid in (v1,v2,v3)}
own_bulk_paths={pa+"/gallery",pa+"/typed-variants",*own_variant_gallery_paths.values()}
def own_bulk_read(path):
 assert path in own_bulk_paths,"unexpected Bulk Media fixture path"
 try:
  q=urllib.request.Request(base+path,method="GET",headers={"Accept":"application/json"})
  with bulk_read_client.open(q,timeout=10) as response:
   assert response.status==200 and response.headers.get_content_type()=="application/json","Bulk Media fixture readback was not successful JSON"
   payload=response.read(65537)
   assert len(payload)<=65536,"Bulk Media fixture readback exceeded the response cap"
  return json.loads(payload)
 except (urllib.error.URLError,OSError,ValueError):
  raise AssertionError("Bulk Media fixture read or JSON decoding failed") from None
def own_bulk_snapshot():
 return {"model":own_bulk_read(pa+"/gallery"),"typed":own_bulk_read(pa+"/typed-variants"),
  "assignments":{vid:own_bulk_read(path) for vid,path in own_variant_gallery_paths.items()}}
# Python's ordinary equality treats True, 1 and 1.0 as equal. Require
# the same JSON types, object fields and list order for these snapshots.
def strict_bulk_json_equal(actual,expected):
 if type(actual) is not type(expected):return False
 if isinstance(actual,dict):
  return actual.keys()==expected.keys() and all(strict_bulk_json_equal(actual[k],expected[k]) for k in actual)
 if isinstance(actual,list):
  return len(actual)==len(expected) and all(strict_bulk_json_equal(a,b) for a,b in zip(actual,expected))
 return actual==expected
assert strict_bulk_json_equal({"a":[True,1,1.0],"b":None},{"b":None,"a":[True,1,1.0]})
assert not strict_bulk_json_equal({"a":[True]},{"a":[1]})
assert not strict_bulk_json_equal({"a":[1]},{"a":[1.0]})
assert not strict_bulk_json_equal({"a":[1,2]},{"a":[2,1]})
assert not strict_bulk_json_equal({"a":None},{})

stable_fields=("sku","canonical","selection","price_vnd","stock","active")
def typed_commercial_identity(rows):
 assert len(rows)==3 and {x["variant_id"] for x in rows}=={v1,v2,v3},"Bulk Media fixture Variant identity mismatch"
 return {x["variant_id"]:{field:x[field] for field in stable_fields} for x in rows}
def check_own_bulk_snapshot(snapshot,media_revision,schema_revision,expected_images):
 assert type(media_revision) is int and type(schema_revision) is int,"Bulk Media fixture revision type mismatch"
 assert strict_bulk_json_equal(snapshot["model"]["revision"],media_revision) and strict_bulk_json_equal(snapshot["model"]["media"],gallery["media"]),"Bulk Media model gallery order, primary or revision mismatch"
 assert strict_bulk_json_equal(snapshot["typed"]["revision"],schema_revision),"Bulk Media typed schema revision mismatch"
 assert strict_bulk_json_equal(typed_commercial_identity(snapshot["typed"]["variants"]),typed_commercial_identity(snap["variants"])),"Bulk Media changed commercial or Variant identity"
 for vid in (v1,v2,v3):
  received=snapshot["assignments"][vid]
  assert strict_bulk_json_equal(received["revision"],media_revision) and strict_bulk_json_equal(received["images"],expected_images[vid]),"Bulk Media assignment order, primary or revision mismatch"

before_bulk=own_bulk_snapshot()
check_own_bulk_snapshot(before_bulk,seed["revision"],seed["schema_revision"],{v1:[],v2:old_second,v3:[]})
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
assert strict_bulk_json_equal(result["previous_schema_revision"],seed["schema_revision"]) and strict_bulk_json_equal(result["schema_revision"],seed["schema_revision"]+1),"Bulk Media schema revision did not advance once"
accepted_bulk=own_bulk_snapshot()
check_own_bulk_snapshot(accepted_bulk,result["revision"],result["schema_revision"],{v1:command["items"][0]["images"],v2:old_second,v3:command["items"][2]["images"]})
assert req("POST",bulk,command,409)["error"]=="STALE_PRODUCT_MODEL"
assert assignments(v1)["images"]==command["items"][0]["images"]
assert strict_bulk_json_equal(own_bulk_snapshot(),accepted_bulk),"rejected stale Bulk Media command changed the own-fixture projection"
print("PASS own Bulk Media staff readback: ordered galleries, coordinated revisions, unchanged failed assignment and commercial identity, complete stale rejection stability.",flush=True)
print("PASS BULK005 one versioned valid/foreign/valid semantic batch, ordering, unaffected rejected row, stale rollback and anonymous denial")

