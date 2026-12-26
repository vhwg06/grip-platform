"""Developer fixture validation; independent QA should author its own assertions."""
import os,json,urllib.request,urllib.error,http.cookiejar,uuid,concurrent.futures
assert not any(k in os.environ for k in ('DATABASE_URL','REDIS_URL','ADMIN_TOKEN','PGPASSWORD'))
base=os.environ['QA_API_URL'];assert base.startswith('http://127.0.0.1:')
j=json.loads(os.environ['QA_FIXTURE_JSON']);assert j['profile']==os.environ['QA_FIXTURE_PROFILE']
def login(role):
    c=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    assert call(c,'/auth/login',{'email':os.environ['QA_'+role+'_EMAIL'],'password':os.environ['QA_'+role+'_PASSWORD']})[0]==200
    return c
def call(c,path,body=None):
    h={'Content-Type':'application/json','Idempotency-Key':str(uuid.uuid4())}
    try:r=c.open(urllib.request.Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers=h),timeout=10)
    except urllib.error.HTTPError as e:r=e
    b=r.read();return r.status,json.loads(b) if b else None
a=login('CUSTOMER')
if j['profile']=='capacity':
    b=login('OTHER')
    items=[{'product_id':'moc','variant_id':'natural','quantity':1}]
    req={'items':items,'zone':'HCM','option_id':j['service_id'],'slot':j['slot']}
    qs=[call(c,'/checkout/quote',req) for c in (a,b)]
    assert all(s==200 for s,_ in qs),qs
    def place(z):
        c,q=z
        return call(c,'/orders',{'items':items,'quote_id':q[1]['id'],'customer_name':'QA Capacity Test','phone':'0900000011','payment_method':'cod'})[0]
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as e:
        statuses=list(e.map(place,zip((a,b),qs)))
    assert sorted(statuses)==[201,409],statuses
    s=next(s for s in call(a,'/checkout/options?zone=HCM')[1]['options'] if s['id']==j['service_id'])
    assert j['slot'] not in s['slots']
elif j['profile']=='split':
    s,g=call(a,'/orders/'+j['order_id']+'/fulfillment');assert s==200 and len(g['groups'])==2
    b=login('OTHER');assert call(b,'/orders/'+j['order_id']+'/fulfillment')[0]==404
elif j['profile']=='members':
    for role,expected in [('CUSTOMER','owner'),('OTHER','admin'),('THIRD','member')]:
        s,d=call(login(role),'/membership/businesses/'+j['business_id']);assert s==200 and d['business']['role']==expected
print('PASS verified synthetic fixture',j['profile'])
