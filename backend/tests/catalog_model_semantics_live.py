"""Scoped MODEL-001/002/005/009/010/013/014/015 regression.
Synthetic localhost GRIP fixture only. No SQL fixture shortcuts."""
import http.cookiejar,json,os,urllib.error,urllib.request,uuid
base=os.environ["GRIP_TEST_API"].rstrip("/")
assert base.startswith(("http://127.0.0.1:","http://localhost:"))
def client():
 return urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
staff,anon=client(),client()
def req(c,method,path,data=None,want=200):
 q=urllib.request.Request(base+path,None if data is None else json.dumps(data).encode(),{"Accept":"application/json","Content-Type":"application/json"},method=method)
 try:r=c.open(q,timeout=10)
 except urllib.error.HTTPError as e:r=e
 raw=r.read();assert r.status==want,(method,path,r.status,raw[:400],want)
 return json.loads(raw) if raw else None
req(staff,"POST","/admin/session",{"token":os.environ["ADMIN_TOKEN"]},204)
category=next(r["name"] for r in req(staff,"GET","/admin/references") if r["kind"]=="category" and r["active"])
key=uuid.uuid4().hex[:10]
a,b="model-a-"+key,"model-b-"+key
pa,pb="/admin/products/"+a,"/admin/products/"+b
name="Ghế Đôn QA "+key
def draft(pid):return {"id":pid,"name":name,"category":category,"description":"Synthetic QA","price_vnd":0,"stock":0,"status":"draft","variants":[]}
def current(pid):return next(x for x in req(staff,"GET","/admin/products") if x["id"]==pid)
def save(path,body,pid,**changes):
 return req(staff,"PUT",path,{**body,"revision":current(pid)["revision"],**changes})
def reject(method,path,body,code,expected=409):
 assert req(staff,method,path,body,expected)["error"]==code
created=req(staff,"POST","/admin/products",draft(a),201)
assert created["slug"]=="ghe-don-qa-"+key and created["id"]==a
second=req(staff,"POST","/admin/products",draft(b),201)
assert second["slug"]=="ghe-don-qa-"+key+"-2"
slug="grip-handle-premium-"+key
saved=save(pa,draft(a),a,slug=slug)
assert saved["slug"]==slug
renamed=save(pa,{**draft(a),"name":"Changed title"},a)
assert renamed["slug"]==slug
prior=current(b)
reject("PUT",pb,{**draft(b),"revision":prior["revision"],"slug":slug},"PRODUCT_SLUG_ALREADY_EXISTS")
assert current(b)["revision"]==prior["revision"] and current(b)["slug"]==prior["slug"]
reject("POST","/admin/products",{**draft("duplicate-"+key),"slug":slug},"PRODUCT_SLUG_ALREADY_EXISTS")
reject("PUT",pa,{**draft(a),"revision":current(a)["revision"],"status":"archived"},"PRODUCT_MODEL_NOT_ACTIVE")
reject("DELETE",pa,None,"INVALID_PRODUCT_LIFECYCLE_TRANSITION")
reject("DELETE","/admin/products/not-found-"+key,None,"PRODUCT_MODEL_NOT_FOUND",404)
assert current(a)["status"]=="draft"
print("PASS normalized generated/unique slug, stable omission after rename, duplicate rejection, draft discontinue/delete guards",flush=True)
# Legacy seed images used the same local ID. Migration must separate entity IDs,
# while preserving the original reusable image paths and primary projection.
seed=[req(staff,"GET","/admin/products/"+pid+"/gallery")["media"][0] for pid in ["moc","noma","cella"]]
assert len({x["id"] for x in seed})==3 and seed[0]["path"]==seed[1]["path"]
asset=seed[0]["path"]; image_id=str(uuid.uuid4()); second_id=str(uuid.uuid4())
def photo(mid):return {"id":mid,"path":asset,"alt":"Test image","primary_image":True}
def gallery(path):return req(staff,"GET",path+"/gallery")
def put_gallery(path,photos):return req(staff,"PUT",path+"/gallery",{"revision":gallery(path)["revision"],"media":photos})
ga=put_gallery(pa,[photo(image_id)])
assert ga["media"][0]["id"]==image_id
gb=gallery(pb)
reject("PUT",pb+"/gallery",{"revision":gb["revision"],"media":[photo(image_id)]},"PRODUCT_IMAGE_ALREADY_OWNED")
assert gallery(pb)==gb
gb=put_gallery(pb,[photo(second_id)])
assert gb["media"][0]["path"]==asset
put_gallery(pa,[])
reject("PUT",pb+"/gallery",{"revision":gb["revision"],"media":[photo(image_id)]},"PRODUCT_IMAGE_ALREADY_OWNED")
assert gallery(pb)=={"revision":gb["revision"],"media":gb["media"]}
put_gallery(pa,[photo(image_id)])
print("PASS disjoint ProductImage owners, reusable asset path, legacy seed dedup, deleted ID reserved and rollback",flush=True)
# Exact typed sale-readiness and terminal lifecycle semantics through normal API.
schema=req(staff,"PUT",pa+"/dimensions",{"revision":0,"dimensions":[]})
preview=req(staff,"POST",pa+"/combinations/preview",{})
made=req(staff,"POST",pa+"/combinations/generate",{"revision":schema["revision"],"selected":[preview["rows"][0]["selection"]]})
vid=made["results"][0]["variant_id"]
typed=pa+"/typed-variants/"+vid
selling={"revision":made["revision"],"price_vnd":90000,"stock":1,"active":True,"default_variant_id":vid}
configured=req(staff,"PUT",typed,selling)
g=gallery(pa)
assignment=req(staff,"PUT",typed+"/gallery",{"revision":g["revision"],"images":[{"media_id":image_id,"primary_image":True}]})
reject("PUT",typed+"/gallery",{"revision":assignment["revision"],"images":[{"media_id":second_id,"primary_image":True}]},"INVALID_VARIANT_MEDIA_ASSIGNMENT",422)
assert req(staff,"GET",typed+"/gallery")["images"]==assignment["images"]
body={**draft(a),"name":"Changed title","slug":slug,"image":asset,"default_variant_id":vid,"preserve_variants":True}
active=save(pa,body,a,status="published")
assert active["status"]=="published" and req(anon,"GET","/catalog/products/"+slug)["model"]["id"]==a
reject("PUT",pa,{**body,"revision":active["revision"],"slug":"changed-published-"+key,"status":"published"},"PRODUCT_MODEL_NOT_DRAFT")
reject("DELETE",pa,None,"INVALID_PRODUCT_LIFECYCLE_TRANSITION")
revision=req(staff,"GET",pa+"/typed-variants")["revision"]
reject("PUT",typed,{"revision":revision,"price_vnd":0,"stock":1,"active":False},"VARIANT_NOT_SALE_READY")
assert req(staff,"GET",pa+"/typed-variants")["revision"]==revision
assert req(anon,"GET","/catalog/products/"+slug)["model"]["id"]==a
discontinued=save(pa,body,a,status="archived")
assert discontinued["status"]=="archived"
req(anon,"GET","/catalog/products/"+slug,want=404)
reject("PUT",pa,{**body,"revision":discontinued["revision"],"status":"published"},"INVALID_PRODUCT_LIFECYCLE_TRANSITION")
reject("DELETE",pa,None,"INVALID_PRODUCT_LIFECYCLE_TRANSITION")
reject("POST","/admin/products",{**draft("archived-slug-"+key),"slug":slug},"PRODUCT_SLUG_ALREADY_EXISTS")
assert current(a)["status"]=="archived" and current(a)["slug"]==slug
print("PASS active invariant, locked slug, explicit discontinue, terminal public removal, forever reserved slug and delete refusal",flush=True)
