"""Canonical references from the admin HTTP interface; ephemeral localhost database only."""
import http.cookiejar,json,os,urllib.error,urllib.request,uuid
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
edit(cat,parent_id=sub["id"],want=422);updated=edit(sub,position=3);assert row(sub)["parent_id"]==cat["id"] and row(sub)["position"]==3;edit(sub,name="conflicting",want=409)
assert req("DELETE","/admin/references/"+cat["id"],want=409)["error"]=="REFERENCE_DELETE_NOT_SUPPORTED";assert row(cat)["active"]
mat=create("material","material-one");fin=create("finish","finish-one",swatch="/media/finish.webp");pack=create("pack","set-of-two",selling_unit="Bộ",quantity=2,base_unit="Chiếc")
req("POST","/admin/references",{"kind":"pack","name":"Bad","code":"bad"},422)
req("POST","/admin/references",{"kind":"material","name":mat["name"],"code":"other"},409)
enum=create("definition","finish-label",value_kind="enum");option=create("option","sage",parent_id=enum["id"])
length=create("definition","depth",value_kind="number",unit="mm");flag=create("definition","assembly",value_kind="boolean");assert length["unit_family"]=="length" and flag["unit"] is None and flag["target_kind"] is None
ref=create("definition","material-ref",value_kind="master_reference",target_kind="material")
text=create("definition","details",value_kind="text")
req("POST","/admin/references",{"kind":"option","name":"bad","code":"bad","parent_id":flag["id"]},422)
pid="test-refs-chair";product={"id":pid,"name":"Mẫu thử","category":sub["name"],"description":"","price_vnd":100000,"stock":3,"status":"draft","image":"/media/sample.webp","default_variant_id":"sample","variants":[{"id":"sample","sku":"SAMPLE-REF-CHAIR","label":"Mẫu","stock":3,"price_vnd":100000}]}
created=req("POST","/admin/products",product,201)
fixed="/admin/products/"+pid+"/fixed-values"
def put(defn,val,want=200):return req("PUT",fixed+"/"+defn["id"],{"value":val,"revision":next(x for x in req("GET","/admin/products") if x["id"]==pid)["revision"]},want)
req("PUT",fixed+"/"+length["id"],{"value":{"amount":20,"unit":"cm"},"revision":0},409)
assert put(length,{"amount":20,"unit":"cm"})["value"]=={"mm":200};assert put(length,{"amount":200,"unit":"mm"})["value"]=={"mm":200}
put(length,{"amount":200,"unit":"USD"},422);assert put(flag,False)["value"] is False
assert put(text,"   Vải     cotton  ")["value"]=="Vải cotton"
assert put(enum,option["id"])["value"]=="sage";put(ref,fin["id"],422);assert put(ref,mat["id"])["value"]==mat["id"]
assert row(enum)["ever_used"] and row(option)["ever_used"] and row(mat)["ever_used"]
pretty=edit(row(option),name="Xanh",position=4,swatch="/media/swatch.webp");assert (pretty["code"],pretty["position"],pretty["swatch"])==("sage",4,"/media/swatch.webp")
assert req("POST","/admin/references",{"kind":"option","code":"sage","name":"duplicate","parent_id":enum["id"]},409)
assert edit(row(length),name="Độ sâu mới",position=3)["unit"]=="mm"
assert req("DELETE","/admin/references/"+option["id"],want=409)["error"]=="ATTRIBUTE_OPTION_IN_USE"
assert put(enum,str(uuid.uuid4()),422)["error"]=="ATTRIBUTE_OPTION_NOT_FOUND"
assert put(ref,str(uuid.uuid4()),422)["error"]=="MASTER_NOT_FOUND"
assert put({"id":str(uuid.uuid4())},"foo",422)["error"]=="ATTRIBUTE_DEFINITION_NOT_FOUND"
edit(row(enum),value_kind="text",want=409);edit(row(option),code="new-used-code",want=409)
inactive=edit(row(option),active=False);put(enum,option["id"],422)
e=next(x for x in req("GET",fixed) if x["definition_id"]==enum["id"]);assert e["value"]=="sage" and e["reference_name"]=="Xanh"
# Existing active products remain readable after their shared Category is deactivated.
req("PUT","/admin/products/"+pid,{**product,"status":"published","revision":next(x for x in req("GET","/admin/products") if x["id"]==pid)["revision"]})
edit(row(sub),active=False);assert req("GET","/products/"+pid,client=guest)["id"]==pid
assert req("POST","/admin/products",{**product,"id":"denied","variants":[],"default_variant_id":None},422)["error"]=="CATEGORY_INACTIVE"
assert req("POST","/admin/products",{**product,"id":"denied-missing","category":"Missing Category","variants":[],"default_variant_id":None},422)["error"]=="CATEGORY_NOT_FOUND"
assert req("GET","/products/"+pid,client=guest)["category"]==sub["name"]
print("PASS typed reference families/options, hierarchy cycle, duplicate key, optimistic conflict, approved units, normalization, matching master only, ever-used metadata, read-safe deactivation, Category publication/assignment guards")

# Non-canonical pack metadata is an independent per-variant command.
pid2="test-refs-pack";root="/admin/products/"+pid2
p2={**product,"id":pid2,"name":"Pack test","category":cat["name"],"variants":[],"default_variant_id":None}
req("POST","/admin/products",p2,201)
d=req("PUT",root+"/dimensions",{"revision":0,"dimensions":[{"definition_id":length["id"],"role":"size","values":[{"amount":30,"unit":"cm"},{"amount":40,"unit":"cm"}]}]})
pre=req("POST",root+"/combinations/preview",{})
result=req("POST",root+"/combinations/generate",{"revision":d["revision"],"selected":[r["selection"] for r in pre["rows"]]})
ids=[x["variant_id"] for x in result["results"]]
before=req("GET",root+"/typed-variants")
edit(row(mat),active=False);assert req("PUT", "/admin/products/"+pid2+"/fixed-values/"+ref["id"], {"value":mat["id"]},422)["error"]=="MASTER_INACTIVE"
old=before["revision"]
a=req("PUT",root+"/typed-variants/"+ids[0]+"/pack",{"revision":old,"pack_id":pack["id"]})
req("PUT",root+"/typed-variants/"+ids[1]+"/pack",{"revision":a["revision"],"pack_id":fin["id"]},422)
inactive_pack=create("pack","inactive-pack",selling_unit="Bộ",quantity=2,base_unit="Chiếc",active=False)
req("PUT",root+"/typed-variants/"+ids[1]+"/pack",{"revision":a["revision"],"pack_id":inactive_pack["id"]},422)
req("PUT",root+"/typed-variants/"+ids[1]+"/pack",{"revision":old,"pack_id":pack["id"]},409)
b=req("PUT",root+"/typed-variants/"+ids[1]+"/pack",{"revision":a["revision"],"pack_id":pack["id"]})
after=req("GET",root+"/typed-variants")
assert [x["canonical"] for x in before["variants"]]==[x["canonical"] for x in after["variants"]]
assert all(x["pack"]==pack["name"] for x in after["variants"])
edit(row(pack),active=False)
assert all(x["pack"]==pack["name"] for x in req("GET",root+"/typed-variants")["variants"])
print("PASS Pack assignment preserves typed canonical/SKU, wrong-kind/inactive/stale failures independent, deactivation preserves history")
