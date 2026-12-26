"""Canonical references from the admin HTTP interface; ephemeral localhost database only."""
import http.cookiejar,json,os,urllib.error,urllib.request
base=os.environ["GRIP_TEST_API"];assert base.startswith(("http://127.0.0.1:","http://localhost:"))
def browser():return urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
staff,guest=browser(),browser()
def req(method,path,body=None,want=200,client=staff):
    q=urllib.request.Request(base+path,None if body is None else json.dumps(body).encode(),{"Content-Type":"application/json"},method=method)
    try:r=client.open(q,timeout=10)
    except urllib.error.HTTPError as e:r=e
    data=r.read();assert r.status==want,(method,path,r.status,data[:300]);return json.loads(data) if data else None
req("GET","/admin/references",want=401,client=guest)
req("POST","/admin/session",{"token":os.environ["ADMIN_TOKEN"]},204)
def create(kind,code,**fields):return req("POST","/admin/references",{"kind":kind,"code":code,"name":code,"position":2,**fields})
def edit(r,want=200,**fields):return req("PUT","/admin/references/"+r["id"],{**r,**fields},want=want)
def rows():return req("GET","/admin/references")
def row(r):return next(x for x in rows() if x["id"]==r["id"])
cat=create("category","seating");sub=create("category","section",parent_id=cat["id"])
edit(cat,parent_id=sub["id"],want=422);updated=edit(sub,position=3);edit(sub,name="conflicting",want=409)
mat=create("material","material-one");fin=create("finish","finish-one",swatch="/media/finish.webp");pack=create("pack","set-of-two",selling_unit="Bộ",quantity=2,base_unit="Chiếc")
req("POST","/admin/references",{"kind":"pack","name":"Bad","code":"bad"},422)
req("POST","/admin/references",{"kind":"material","name":mat["name"],"code":"other"},409)
enum=create("definition","finish-label",value_kind="enum");option=create("option","sage",parent_id=enum["id"])
length=create("definition","depth",value_kind="number",unit="mm");flag=create("definition","assembly",value_kind="boolean")
ref=create("definition","material-ref",value_kind="master_reference",target_kind="material")
text=create("definition","details",value_kind="text")
req("POST","/admin/references",{"kind":"option","name":"bad","code":"bad","parent_id":flag["id"]},422)
pid="test-refs-chair";product={"id":pid,"name":"Mẫu thử","category":sub["name"],"description":"","price_vnd":100000,"stock":3,"status":"draft","image":"/media/sample.webp","default_variant_id":"sample","variants":[{"id":"sample","sku":"SAMPLE-REF-CHAIR","label":"Mẫu","stock":3,"price_vnd":100000}]}
created=req("POST","/admin/products",product,201)
fixed="/admin/products/"+pid+"/fixed-values"
def put(defn,val,want=200):return req("PUT",fixed+"/"+defn["id"],{"value":val},want)
assert put(length,{"amount":20,"unit":"cm"})["value"]=={"mm":200};assert put(length,{"amount":200,"unit":"mm"})["value"]=={"mm":200}
put(length,{"amount":200,"unit":"USD"},422);assert put(flag,False)["value"] is False
assert put(text,"   Vải     cotton  ")["value"]=="Vải cotton"
assert put(enum,option["id"])["value"]=="sage";put(ref,fin["id"],422);assert put(ref,mat["id"])["value"]==mat["id"]
assert row(enum)["ever_used"] and row(option)["ever_used"] and row(mat)["ever_used"]
edit(row(enum),value_kind="text",want=409);edit(row(option),code="new-used-code",want=409)
inactive=edit(row(option),active=False);put(enum,option["id"],422)
e=next(x for x in req("GET",fixed) if x["definition_id"]==enum["id"]);assert e["value"]=="sage" and e["reference_name"]=="sage"
# Existing active products remain readable after their shared Category is deactivated.
req("PUT","/admin/products/"+pid,{**product,"status":"published","revision":next(x for x in req("GET","/admin/products") if x["id"]==pid)["revision"]})
edit(row(sub),active=False);assert req("GET","/products/"+pid,client=guest)["id"]==pid
req("POST","/admin/products",{**product,"id":"denied","variants":[],"default_variant_id":None},422)
assert req("GET","/products/"+pid,client=guest)["category"]==sub["name"]
print("PASS typed reference families/options, hierarchy cycle, duplicate key, optimistic conflict, approved units, normalization, matching master only, ever-used metadata, read-safe deactivation, Category publication/assignment guards")
