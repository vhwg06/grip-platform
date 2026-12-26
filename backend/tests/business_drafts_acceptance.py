"""B2B draft and publication gates on a fresh isolated loopback API."""
import os, json, http.cookiejar, urllib.request, urllib.error
base=os.environ['GRIP_TEST_API'].rstrip('/')
assert base.startswith(('http://127.0.0.1:', 'http://localhost:'))
def browser():return urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
customer,staff,other=browser(),browser(),browser()
def req(c,m,p,b=None,want=200):
    r=urllib.request.Request(base+p,None if b is None else json.dumps(b).encode(),{'Content-Type':'application/json'},method=m)
    try:res=c.open(r,timeout=15)
    except urllib.error.HTTPError as e:res=e
    data=res.read();assert res.status==want,(m,p,res.status,data[:300])
    return json.loads(data) if data else None
req(customer,'POST','/auth/login',{'email':os.environ['GRIP_TEST_EMAIL'],'password':os.environ['GRIP_TEST_PASSWORD']})
req(staff,'POST','/admin/session',{'token':os.environ['ADMIN_TOKEN']},204)
org=req(customer,'POST','/membership/businesses',{'name':'Draft QA synthetic'},201)
row=req(customer,'POST','/business/requests',{'business_id':org['id'],'request_type':'planning_help','summary':'Synthetic test','requirements':'Seating for the test'},201)
path='/business/requests/'+row['id']; admin='/admin'+path
assert req(staff,'GET',admin)['request']['business_name']=='Draft QA synthetic'
p={'summary':'Initial concept','items':[{'product_id':'moc','variant_id':'natural','quantity':1}], 'notes':'staff confidential','draft':True}
r=req(staff,'POST',admin+'/proposal',p);draft=r['proposals'][0];assert draft['status']=='draft' and draft['shared_at'] is None
assert req(customer,'GET',path)['proposals']==[];req(other,'GET',path,want=401)
r=req(staff,'POST',admin+'/proposal',{**p,'summary':'Updated private concept'});assert r['proposals'][0]['id']==draft['id']
r=req(staff,'POST',admin+'/proposal/'+draft['id']+'/share');assert r['proposals'][0]['status']=='shared'
r=req(customer,'GET',path);assert r['proposals'][0]['summary']=='Updated private concept' and 'notes' not in r['proposals'][0]
req(staff,'POST',admin+'/proposal/'+draft['id']+'/share',want=409)
r=req(staff,'POST',admin+'/quotation',{'proposal_id':draft['id'],'draft':True});q=r['quotations'][0]
assert q['status']=='draft';assert not req(customer,'GET',path)['quotations']
req(customer,'POST',path+'/accept',{'quotation_id':q['id']},409)
r=req(staff,'POST',admin+'/quotation/'+q['id']+'/issue');assert r['quotations'][0]['status']=='issued'
r=req(customer,'GET',path);assert r['quotations'][0]['id']==q['id']
req(customer,'POST',path+'/revisions',{'note':'Need two benches'})
assert req(customer,'GET',path)['proposals'][0]['version']==1
p['items'][0]['quantity']=2
r=req(staff,'POST',admin+'/proposal',p);nextp=r['proposals'][-1];assert nextp['id']!=draft['id'] and nextp['version']==2
assert len(req(customer,'GET',path)['proposals'])==1
r=req(staff,'POST',admin+'/proposal/'+nextp['id']+'/share');assert r['proposals'][0]['status']=='superseded'
q2=req(staff,'POST',admin+'/quotation',{'proposal_id':nextp['id']})['quotations'][-1]
r=req(customer,'POST',path+'/accept',{'quotation_id':q2['id']});assert r['handoff']['order_id'] is None
assert not req(customer,'GET','/orders')
print('PASS Business Solutions private drafts, explicit share/issue, revisions preserve old history, acceptance not an Order')
