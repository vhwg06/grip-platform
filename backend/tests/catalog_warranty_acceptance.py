"""MODEL004 authored warranty summary: disposable localhost API, no direct DB setup."""
import os,uuid,json,urllib.request,urllib.error,http.cookiejar
base=os.environ["GRIP_TEST_API"].rstrip("/")
assert base.startswith(("http://127.0.0.1:","http://localhost:"))
def client():return urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
staff,guest=client(),client()
def req(method,path,data=None,want=200,ctx=staff):
 q=urllib.request.Request(base+path,None if data is None else json.dumps(data).encode(),{"Content-Type":"application/json"},method=method)
 try:r=ctx.open(q,timeout=15)
 except urllib.error.HTTPError as e:r=e
 raw=r.read();assert r.status==want,(method,path,r.status,raw[:350],want)
 return json.loads(raw) if raw else None
req("POST","/admin/session",{"token":os.environ["ADMIN_TOKEN"]},204)
key=uuid.uuid4().hex[:10]
pid="warranty-"+key;root="/admin/products/"+pid
category=next(x["name"] for x in req("GET","/admin/references") if x["kind"]=="category" and x["active"])
base_body={"id":pid,"slug":pid,"name":"Warranty MODEL004 "+key,"category":category,"description":"Synthetic description","status":"draft","price_vnd":0,"stock":0,"variants":[]}
created=req("POST","/admin/products",base_body,201)
assert created["warranty_summary"] is None
def saved():return next(x for x in req("GET","/admin/products") if x["id"]==pid)
def ref(kind,prefix,**fields):return req("POST","/admin/references",{"kind":kind,"code":prefix+"-"+key,"name":prefix+"-"+key,**fields})
material=ref("material","material");pack=ref("pack","pack",selling_unit="Bộ",quantity=2,base_unit="Chiếc")
mat_ref=ref("definition","material-ref",value_kind="master_reference",target_kind="material")
pack_ref=ref("definition","pack-ref",value_kind="master_reference",target_kind="pack")
dim_ref=ref("definition","measurement",value_kind="number",unit="mm")
def fixed(d,value,want=200):return req("PUT",root+"/fixed-values/"+d["id"],{"revision":saved()["revision"],"value":value},want)
fixed(mat_ref,material["id"]);fixed(pack_ref,pack["id"])
assert fixed(dim_ref,{"amount":20,"unit":"cm"})["value"]=={"mm":200}
assert fixed(dim_ref,{"amount":200,"unit":"mm"})["value"]=={"mm":200}
fixed(dim_ref,{"amount":200,"unit":"USD"},422)
typed=req("PUT",root+"/dimensions",{"revision":0,"dimensions":[]})
pre=req("POST",root+"/combinations/preview",{})
gen=req("POST",root+"/combinations/generate",{"revision":pre["revision"],"selected":[pre["rows"][0]["selection"]]})
vid=gen["results"][0]["variant_id"]
varpath=root+"/typed-variants/"+vid
req("PUT",varpath,{"revision":gen["revision"],"price_vnd":99000,"stock":4,"active":True,"default_variant_id":vid})
summary="Bảo hành thử nghiệm 18 tháng. Điều kiện theo mô tả sản phẩm."
typed_body={**base_body,"description":"Updated model description","preserve_variants":True,"default_variant_id":vid,"image":"/assets/storefront/21a9cbcb40e42432.webp"}
def update(changes,expected=200):
 return req("PUT",root,{**typed_body,"revision":saved()["revision"],**changes},expected)
authored=update({"warranty_summary":"  "+summary+"  "})
assert authored["warranty_summary"]==summary and authored["description"]=="Updated model description"
assert req("GET",root+"/storefront-preview")["model"]["warranty_summary"]==summary
req("GET","/catalog/products/"+pid,want=404,ctx=guest)
before=saved()
assert update({"warranty_summary":"x"*2001},422)["error"]=="INVALID_WARRANTY_SUMMARY"
assert saved()==before
published=update({"status":"published"})
assert published["warranty_summary"]==summary
def detail():return req("GET","/catalog/products/"+pid,ctx=guest)
d=detail();assert d["model"]["warranty_summary"]==summary and d["model"]["description"]=="Updated model description"
fixed_rows={r["definition_id"]:r for r in d["fixed_values"]}
assert fixed_rows[mat_ref["id"]]["reference_name"]==material["name"]
assert fixed_rows[pack_ref["id"]]["reference_name"]==pack["name"]
assert fixed_rows[dim_ref["id"]]["value"]=={"mm":200}
def safe(v):
 if isinstance(v,dict):
  assert not set(v)&{"stock","inventory","warehouse","order","purchase_limit","warranty_claim","warranty_claims","warranty_claim_state"}
  for x in v.values():safe(x)
 elif isinstance(v,list):
  for x in v:safe(x)
safe(d)
vs=req("GET",root+"/typed-variants")
req("PUT",varpath,{"revision":vs["revision"],"price_vnd":99000,"stock":7,"active":True})
assert detail()==d and saved()["warranty_summary"]==summary
new="Đã chỉnh sửa tóm tắt bảo hành."
revised=update({"status":"published","warranty_summary":new})
assert revised["warranty_summary"]==new and detail()["model"]["warranty_summary"]==new
assert req("PUT",root,{**typed_body,"status":"published","revision":published["revision"],"warranty_summary":"stale"},409)["error"]=="STALE_PRODUCT_MODEL"
assert detail()["model"]["warranty_summary"]==new
cleared=update({"status":"published","warranty_summary":None})
assert cleared["warranty_summary"] is None and detail()["model"]["warranty_summary"] is None
req("PUT",root,{**typed_body,"status":"published","revision":cleared["revision"],"warranty_summary":"unauthorized"},401,guest)
assert detail()["model"]["warranty_summary"] is None
print("PASS MODEL004 optional typed authored warranty summary, description/fixed values/Pack/measurement, private preview, public update, stock-only invariance, validation/CAS/clear/private guard, no operational fields")

