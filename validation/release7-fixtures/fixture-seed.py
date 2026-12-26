"""Provision disposable QA scenarios via public/authorized HTTP, never direct order writes."""
import json, os, urllib.request, http.cookiejar, uuid
base='http://127.0.0.1:'+os.environ['API_PORT']+'/api/v1'
def client():
    return urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def req(c,path,body=None,method=None,want=200):
    headers={'Accept':'application/json','Idempotency-Key':str(uuid.uuid4())}
    if body is not None: headers['Content-Type']='application/json'
    with c.open(urllib.request.Request(base+path,data=json.dumps(body).encode() if body is not None else None,method=method,headers=headers),timeout=10) as r:
        assert r.status==want,(path,r.status,want)
        raw=r.read()
        return json.loads(raw) if raw else None
def login(role):
    c=client()
    req(c,'/auth/login',{'email':os.environ[role+'_EMAIL'],'password':os.environ[role+'_PASSWORD']})
    return c
profile=os.environ['QA_FIXTURE_PROFILE']
info={'profile':profile,'release':'9cefccb1eaa3251e68354bf8a61ac97c62e0c1fd'}
if profile=='split':
    customer=login('CUSTOMER');staff=client()
    req(staff,'/admin/session',{'token':os.environ['ADMIN_TOKEN']},want=204)
    items=[{'product_id':'moc','variant_id':'natural','quantity':1},{'product_id':'moc','variant_id':'dark','quantity':1}]
    service=next(s for s in req(customer,'/checkout/options?zone=HCM')['options'] if s['id']=='hcm-delivery')
    quote=req(customer,'/checkout/quote',{'items':items,'zone':'HCM','option_id':service['id'],'slot':service['slots'][0]})
    order=req(customer,'/orders',{'items':items,'quote_id':quote['id'],'customer_name':'QA Split Fixture','phone':'0900000011','delivery_address':'Synthetic QA address','payment_method':'cod'},want=201)
    p='/orders/'+order['id']+'/fulfillment'
    initial=req(customer,p)['groups'];assert len(initial)==1
    g=initial[0]
    req(staff,'/admin/orders/'+order['id']+'/fulfillments/'+g['id']+'/split',{'items':[g['allocations'][0]],'version':g['version']})
    groups=req(customer,p)['groups'];assert len(groups)==2 and sum(len(g['allocations']) for g in groups)==2 and all(g['status']=='preparing' for g in groups)
    info.update(order_id=order['id'],order_reference=order['code'],groups=groups,origin='actual COD checkout, then authorized staff split')
elif profile=='capacity':
    options=req(client(),'/checkout/options?zone=HCM')['options']
    s=next(s for s in options if s['id']=='hcm-pickup');assert s['slots']
    info.update(service_id=s['id'],slot=s['slots'][0],capacity=1,origin='synthetic service configuration, no reservations')
elif profile=='members':
    c=login('CUSTOMER');other=login('OTHER');third=login('THIRD')
    b=req(c,'/membership/businesses',{'name':'QA Three Member Studio'},want=201)
    for role,recipient,target in [('admin','OTHER',other),('member','THIRD',third)]:
        invitation=req(c,'/membership/businesses/'+b['id']+'/invitations',{'email':os.environ[recipient+'_EMAIL'],'role':role},want=201)
        req(target,'/membership/invitations/'+invitation['id'],{'accept':True},want=204)
    d=req(c,'/membership/businesses/'+b['id'])
    assert sorted(m['role'] for m in d['members'])==['admin','member','owner']
    info.update(business_id=b['id'],business_name=b['name'],origin='real membership create, invitation and acceptance')
print(json.dumps(info,ensure_ascii=False,separators=(',',':')))
