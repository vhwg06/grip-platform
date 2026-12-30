"""Regression for release-4 commerce defects. Disposable localhost QA DB only."""
import os,json,uuid,urllib.request,urllib.error,http.cookiejar
base=os.environ["GRIP_TEST_API"].rstrip("/")
assert base.startswith(("http://127.0.0.1:","http://localhost:"))
c=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def request(method,path,body=None,want=200):
 headers={"Accept":"application/json","Idempotency-Key":str(uuid.uuid4())}
 if body is not None:headers["Content-Type"]="application/json"
 req=urllib.request.Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers=headers,method=method)
 try:r=c.open(req,timeout=10)
 except urllib.error.HTTPError as e:r=e
 raw=r.read();assert r.status in ((want,) if isinstance(want,int) else want),(method,path,r.status,raw[:500])
 return json.loads(raw) if raw else None
i=[{"product_id":"moc","variant_id":"natural","quantity":1},{"product_id":"moc","variant_id":"dark","quantity":1}]
d=next(x for x in request("GET","/checkout/options?zone=HCM")["options"] if x["id"]=="hcm-delivery")
assert all({"product_id":"moc","variant_id":v} in d["assembly_eligible_variants"] for v in ("natural","dark"))
base_req={"items":i,"zone":"HCM","option_id":d["id"],"slot":d["slots"][0],"assembly_consent":True}
q=request("POST","/checkout/quote",{**base_req,"assembly_lines":[i[0]]})
snap=q["snapshot"];assert snap["assembly_vnd"]==d["assembly_vnd"]
a=snap["assembly_lines"][0];assert a["variant_id"]=="natural" and a["quantity"]==1 and a["total_vnd"]==d["assembly_vnd"]
assert snap["total_vnd"]==snap["commercial"]["total_vnd"]+snap["assembly_vnd"]
assert snap["assembly_service"]["schedule_mode"]=="same_day_delivery" and snap["assembly_service"]["slot"]==base_req["slot"]
two=request("POST","/checkout/quote",{**base_req,"assembly_lines":i})["snapshot"]
assert two["assembly_vnd"]==2*d["assembly_vnd"] and {x["variant_id"] for x in two["assembly_lines"]}=={"natural","dark"}
for bad in [{"assembly":True},{"assembly_lines":[{**i[0],"quantity":2}]},{"assembly_lines":[i[0],i[0]]},{"assembly_lines":[{"product_id":"noma","variant_id":"natural","quantity":1}]},{"assembly_lines":[i[0]],"assembly_consent":False}]:
 request("POST","/checkout/quote",{**base_req,**bad},want=(409,422))
print("PASS line-scoped assembly association, fee, schedule and invalid selections",flush=True)
order_body={"items":i,"quote_id":q["id"],"customer_name":"QA Synthetic","phone":"0900000011","delivery_address":"QA delivery address","payment_method":"cod"}
order=request("POST","/orders",order_body,201)
assert order["checkout_snapshot"]["assembly_lines"]==snap["assembly_lines"] and order["total_vnd"]==snap["total_vnd"]
f=request("GET","/orders/"+order["id"]+"/fulfillment")["groups"][0]
assert f["reschedule_blocked_reason"]=="ASSEMBLY_REPLAN_REQUIRED" and not f["reschedule_slots"]
request("POST","/orders/"+order["id"]+"/fulfillments/"+f["id"]+"/reschedule",{"version":f["version"],"slot":d["slots"][1]},409)
p=next(x for x in request("GET","/checkout/options?zone=HN")["options"] if x["id"]=="hn-pickup")
assert p["venue"] and not p["assembly_eligible_variants"]
pq=request("POST","/checkout/quote",{"items":[i[0]],"zone":"HN","option_id":p["id"],"slot":p["slots"][0],"alternate_collector":"QA Alternate"})
request("POST","/checkout/quote",{"items":[i[0]],"zone":"HN","option_id":p["id"],"slot":p["slots"][0],"assembly_lines":[i[0]],"assembly_consent":True},want=(409,422))
pickup=request("POST","/orders",{"items":[i[0]],"quote_id":pq["id"],"customer_name":"QA Buyer","phone":"0900000022","payment_method":"cod"},201)
assert pickup["delivery_address"]=="" and pickup["checkout_snapshot"]["fulfillment"]["venue"]==p["venue"]
assert pickup["checkout_snapshot"]["fulfillment"]["alternate_collector"]=="QA Alternate"
assert pickup["total_vnd"]==pq["snapshot"]["total_vnd"]
print("PASS pickup without delivery address; venue and alternate collector preserved",flush=True)
