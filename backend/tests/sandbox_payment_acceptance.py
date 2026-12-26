"""No external money movement: inject sandbox outcome in explicitly enabled local API."""
import os,uuid,json,http.cookiejar,urllib.request,urllib.error
base=os.environ['GRIP_TEST_API'].rstrip('/')
assert base.startswith(('http://127.0.0.1:', 'http://localhost:'))
def browser():return urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
user,other=browser(),browser()
def req(c,m,p,b=None,want=200,h=None):
    r=urllib.request.Request(base+p,None if b is None else json.dumps(b).encode(),{'Content-Type':'application/json',**(h or {})},method=m)
    try:res=c.open(r,timeout=15)
    except urllib.error.HTTPError as e:res=e
    data=res.read();assert res.status==want,(m,p,res.status,data[:300]);return json.loads(data) if data else None
items=[{'product_id':'moc','variant_id':'natural','quantity':1}]
def quote(c):
    o=req(c,'GET','/checkout/options?zone=HCM')['options'][0]
    return req(c,'POST','/checkout/quote',{'items':items,'zone':'HCM','option_id':o['id'],'slot':o['slots'][0]})
q=quote(user);methods=req(user,'GET','/checkout/payment-methods')['methods']
if os.environ.get('GRIP_SANDBOX_TENDER')!='true':
    assert [x['id'] for x in methods]==['cod'];req(user,'POST','/checkout/payment-attempts',{'quote_id':q['id'],'outcome':'approve'},404)
    print('PASS sandbox unavailable by default')
    raise SystemExit
assert {m['id'] for m in methods}=={'cod','sandbox'}
def attempt(c,qid,outcome,want=201):return req(c,'POST','/checkout/payment-attempts',{'quote_id':qid,'outcome':outcome},want)
declined=attempt(user,q['id'],'decline');assert declined['status']=='declined'
attempt(other,q['id'],'approve',409)
body={'items':items,'quote_id':q['id'],'customer_name':'QA','phone':'0900000000','delivery_address':'QA delivery','payment_method':'sandbox'}
headers={'Idempotency-Key':str(uuid.uuid4())}
req(user,'POST','/orders',{**body,'payment_attempt_id':declined['id']},409,headers)
assert not req(user,'GET','/orders')
a=attempt(user,q['id'],'approve');assert a['amount_vnd']==q['snapshot']['total_vnd'] and a['status']=='authorized'
req(user,'POST','/orders',body,409,headers)
b={**body,'payment_attempt_id':a['id']}
created=req(user,'POST','/orders',b,201,headers);assert created['checkout_snapshot']['payment']['status']=='sandbox_authorized'
assert req(user,'POST','/orders',b,200,headers)['id']==created['id']
req(user,'POST','/orders',b,409,{'Idempotency-Key':str(uuid.uuid4())})
assert len(req(user,'GET','/orders'))==1
print('PASS sandbox disabled-by-default methods, declined token does not place/consume, cross-owner denial, authorized atomic order, idempotent replay')
