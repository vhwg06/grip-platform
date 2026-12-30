"""Developer regression: disposable local GRIP only."""
import os,uuid,json,urllib.request,urllib.error,http.cookiejar
base=os.environ["GRIP_TEST_API"];assert base.startswith(("http://127.0.0.1:","http://localhost:"))
def client():return urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
admin,anon=client(),client()
def req(c,method,path,data=None,want=200):
 q=urllib.request.Request(base+path,None if data is None else json.dumps(data).encode(),{"Content-Type":"application/json"},method=method)
 try:r=c.open(q,timeout=10)
 except urllib.error.HTTPError as e:r=e
 raw=r.read();assert r.status==want,(method,path,r.status,raw[:350]);return json.loads(raw) if raw else None
req(admin,"POST","/admin/session",{"token":os.environ["ADMIN_TOKEN"]},204)
category=next(r["name"] for r in req(admin,"GET","/admin/references") if r["kind"]=="category" and r["active"])
pid="readiness-"+uuid.uuid4().hex[:8];path="/admin/products/"+pid
draft={"id":pid,"name":"QA draft readiness","category":category,"description":"","price_vnd":0,"stock":0,"status":"draft","variants":[]}
p=req(admin,"POST","/admin/products",draft,201)
slug=p["slug"];assert slug=="qa-draft-readiness" and slug!=pid
ready=req(admin,"GET",path+"/readiness")
codes={"MISSING_PRIMARY_MEDIA","NO_SALE_READY_VARIANT","DEFAULT_VARIANT_REQUIRED"}
assert not ready["ready"] and ready["passed_count"]+len(ready["blockers"])==ready["total_count"] and {x["code"] for x in ready["blockers"]}==codes
assert all(set(x)=={"code","scope","target_id","section","field","message"} for x in ready["blockers"])
assert req(admin,"GET","/admin/readiness/products")[pid]==ready
assert req(anon,"GET",path+"/readiness",want=401)["error"]
rejected=req(admin,"PUT",path,{**draft,"status":"published","revision":p["revision"]},422)
assert rejected["error"]=="PRODUCT_NOT_PUBLISHABLE" and {x["code"] for x in rejected["issues"]}==codes and rejected["readiness"]==ready
saved=next(r for r in req(admin,"GET","/admin/products") if r["id"]==pid)
assert saved["revision"]==p["revision"] and saved["status"]=="draft"
req(anon,"GET","/catalog/products/"+slug,want=404)
# Gallery changes increment schema version by exactly one, but an unrelated stale writer still fails.
schema=req(admin,"PUT",path+"/dimensions",{"revision":0,"dimensions":[]})
pre=req(admin,"POST",path+"/combinations/preview",{})
made=req(admin,"POST",path+"/combinations/generate",{"revision":pre["revision"],"selected":[pre["rows"][0]["selection"]]})
vid=made["results"][0]["variant_id"];old=made["revision"]
gallery=req(admin,"GET",path+"/gallery")
media=req(admin,"PUT",path+"/gallery",{"revision":gallery["revision"],"media":[{"id":"primary","path":"/assets/storefront/21a9cbcb40e42432.webp","alt":"Test","primary_image":True}]})
assert media["previous_schema_revision"]==old and media["schema_revision"]==old+1
vpath=path+"/typed-variants/"+vid
selling={"price_vnd":100000,"stock":2,"active":True,"default_variant_id":vid}
req(admin,"PUT",vpath,{**selling,"revision":old},409)
saved_selling=req(admin,"PUT",vpath,{**selling,"revision":media["schema_revision"]})
# Another writer now changes the variant; the gallery ACK must reveal the preceding revision
# rather than pretending the older open editor was current.
other=client();req(other,"POST","/admin/session",{"token":os.environ["ADMIN_TOKEN"]},204)
later=req(other,"PUT",vpath,{**selling,"price_vnd":120000,"revision":saved_selling["revision"]})
media2=req(admin,"PUT",path+"/gallery",{"revision":media["revision"],"media":media["media"]})
assert media2["previous_schema_revision"]==later["revision"] and media2["previous_schema_revision"]!=saved_selling["revision"]
req(admin,"PUT",vpath,{**selling,"revision":saved_selling["revision"]},409)
ready=req(admin,"GET",path+"/readiness")
assert ready["ready"] and ready["passed_count"]==ready["total_count"]
saved=next(r for r in req(admin,"GET","/admin/products") if r["id"]==pid)
published=req(admin,"PUT",path,{**draft,"revision":saved["revision"],"image":saved["image"],"default_variant_id":vid,"preserve_variants":True,"status":"published"})
assert published["status"]=="published" and published["slug"]==slug
assert req(anon,"GET","/catalog/products/"+slug)["model"]["id"]==pid
print("PASS derived readiness, 422 rollback + private draft, own gallery revision propagation and stale refusal; publish valid saved model")
