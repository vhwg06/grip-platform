"""Synthetic real HTTP regression: address belongs only to delivery; rollback on missing."""
import os,json,uuid,http.cookiejar,urllib.request,urllib.error
from urllib.parse import urlsplit
base=os.environ['GRIP_TEST_API'].rstrip('/')
assert urlsplit(base).hostname in ('127.0.0.1','localhost')
c=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def req(method,path,body=None,want=200,key=None):
    headers={'Content-Type':'application/json'}
    if key:headers['Idempotency-Key']=key
    request=urllib.request.Request(base+path,None if body is None else json.dumps(body).encode(),headers,method=method)
    try:res=c.open(request,timeout=15)
    except urllib.error.HTTPError as e:res=e
    data=res.read();assert res.status==want,(method,path,res.status,data[:300])
    return json.loads(data) if data else None
items=[{'product_id':'moc','variant_id':'natural','quantity':1}]
def quote(method):
    service=next(o for o in req('GET','/checkout/options?zone=HCM')['options'] if o['method']==method)
    return req('POST','/checkout/quote',{'items':items,'zone':'HCM','option_id':service['id'],'slot':service['slots'][0]})
def placement(q):
    return {'items':items,'quote_id':q['id'],'customer_name':'Synthetic QA','phone':'0900000000','payment_method':'cod'}
# Delivery omitted: quote is not consumed and inventory/slot reservations roll back.
q=quote('delivery');body=placement(q);key=str(uuid.uuid4())
req('POST','/orders',body,422,key);assert not req('GET','/orders')
order=req('POST','/orders',{**body,'delivery_address':'Synthetic test delivery address'},201,key)
assert order['delivery_address']=='Synthetic test delivery address'
# Pickup can omit delivery_address entirely (no fake address).
q=quote('pickup');body=placement(q);key=str(uuid.uuid4())
pickup=req('POST','/orders',body,201,key)
assert pickup['delivery_address']=='' and pickup['checkout_snapshot']['fulfillment']['method']=='pickup'
assert req('POST','/orders',body,200,key)['id']==pickup['id']
assert len(req('GET','/orders'))==2
print('PASS delivery address requirement and rollback; pickup without address; persisted method and idempotent replay')
