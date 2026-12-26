"""Synthetic typed fixed Pack fixture using actual authorized API only."""
import uuid
def req(c,m,path,data=None):
 r=c.fetch("/api/v1"+path,method=m,data=data)
 assert r.ok,(m,path,r.status,r.text()[:500])
 return r.json() if r.status!=204 else None
def seed(staff):
 suffix=uuid.uuid4().hex[:6]
 packdef=req(staff,"POST","/admin/references",{"kind":"definition","code":"qa-pack-"+suffix,"name":"Quy cách QA","value_kind":"master_reference","target_kind":"pack"})
 pack=req(staff,"POST","/admin/references",{"kind":"pack","code":"qa-four-"+suffix,"name":"Bộ 4 QA","quantity":4,"selling_unit":"bộ","base_unit":"chiếc"})
 finish=req(staff,"POST","/admin/references",{"kind":"definition","code":"qa-finish-"+suffix,"name":"Hoàn thiện QA","value_kind":"enum"})
 red=req(staff,"POST","/admin/references",{"kind":"option","code":"qa-red-"+suffix,"name":"Red","parent_id":finish["id"]})
 pid="qa-fixed-pack-"+suffix;name="Ghế QA bộ cố định "+suffix
 model=req(staff,"POST","/admin/products",{"id":pid,"name":name,"category":"Ghế băng","description":"Synthetic fixed pack fixture","price_vnd":0,"stock":0,"status":"draft","image":"/assets/storefront/21a9cbcb40e42432.webp","variants":[]})
 root="/admin/products/"+pid
 req(staff,"PUT",root+"/fixed-values/"+packdef["id"],{"value":pack["id"],"revision":model["revision"]})
 revision=req(staff,"GET",root+"/dimensions")["revision"]
 revision=req(staff,"PUT",root+"/dimensions",{"revision":revision,"dimensions":[{"definition_id":finish["id"],"role":"finish","values":[red["id"]]}]})["revision"]
 sku="QA-PACK-"+suffix.upper()
 made=req(staff,"POST",root+"/variants/create",{"revision":revision,"selection":{finish["id"]:red["id"]},"sku":sku})
 variant=made["variant_id"];revision=made["revision"]
 req(staff,"PUT",root+"/typed-variants/"+variant,{"revision":revision,"price_vnd":120000,"stock":8,"active":True,"default_variant_id":variant})
 gallery=req(staff,"GET",root+"/gallery")
 req(staff,"PUT",root+"/gallery",{"revision":gallery["revision"],"media":[{"id":"qa-pack-main-"+suffix,"path":"/assets/storefront/21a9cbcb40e42432.webp","alt":"QA pack","primary_image":True}]})
 fresh=next(x for x in req(staff,"GET","/admin/products") if x["id"]==pid)
 req(staff,"PUT",root,{**{k:fresh[k] for k in ("id","name","slug","category","description","price_vnd","stock","image","revision","default_variant_id")},"preserve_variants":True,"status":"published","variants":[]})
 return pid,fresh["slug"],name,variant,sku.lower(),pack["id"]
