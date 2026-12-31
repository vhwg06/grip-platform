"""B2B draft and publication gates on a fresh isolated loopback API."""
import os, json, http.cookiejar, urllib.request, urllib.error, urllib.parse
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

# Observe the existing current owner's request-list projection at the known
# stages of this already-created isolated fixture. Do not add any mutations.
class OwnedListNoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def owned_list_reader():
    try:
        parts=urllib.parse.urlsplit(base)
        loopback=(parts.scheme=='http' and parts.hostname in ('127.0.0.1','localhost')
                  and parts.username is None and parts.password is None
                  and parts.port is not None and 1<=parts.port<=65535
                  and parts.path=='/api/v1' and not parts.query and not parts.fragment)
    except ValueError:
        loopback=False
    assert loopback, 'owned request list requires exact loopback API base'
    owner_processors=[h for h in customer.handlers if isinstance(h,urllib.request.HTTPCookieProcessor)]
    assert len(owner_processors)==1, 'missing existing owner session processor'
    # A separate read-only client shares only the existing owner's jar.
    # Never reconfigure the ordinary fixture opener or follow a 3xx.
    return urllib.request.build_opener(urllib.request.ProxyHandler({}),
        urllib.request.HTTPCookieProcessor(owner_processors[0].cookiejar),OwnedListNoRedirect())

def assert_owned_request_list(expected, status):
    stable=('id','business_id','owner_id','request_type','summary','requirements')
    assert isinstance(expected,dict) and all(k in expected and k in row for k in stable), 'missing existing public request fixture'
    assert row['business_id']==org['id'] and row['id'], 'missing existing owned request identity'
    assert expected.get('status')==status, 'existing public request fixture not at intended stage'
    assert all(expected[k]==row[k] for k in stable), 'existing public request identity changed'
    url=base+'/business/requests?'+urllib.parse.urlencode({'business_id':org['id']})
    # Reuse the already-authorized owner's existing session. Bound response
    # bytes and report only fixed failure labels/status, never bodies/IDs.
    reader=owned_list_reader()
    request=urllib.request.Request(url,headers={'Accept':'application/json'},method='GET')
    try:
        with reader.open(request,timeout=15) as res:
            response_status=res.status
            same_target=res.geturl()==url
            body=res.read(65537)
    except urllib.error.HTTPError as e:
        response_status=e.code
        e.close()
        raise AssertionError('owned request list HTTP status '+str(response_status)) from None
    except Exception:
        raise AssertionError('owned request list read failed') from None
    assert response_status==200 and same_target, 'owned request list unexpected response'
    assert len(body)<=65536, 'owned request list response exceeds fixture bound'
    try:
        listed=json.loads(body)
    except ValueError:
        raise AssertionError('owned request list invalid JSON') from None
    assert isinstance(listed,list) and len(listed)==1 and isinstance(listed[0],dict), 'owned request list expected one existing fixture row'
    item=listed[0]
    assert not {'business_name','acting_display_name'}.intersection(item), 'owned request list exposed staff enrichment'
    assert item==expected, 'owned request list differs from current public request projection'

assert_owned_request_list(row,'submitted')
assert req(staff,'GET',admin)['request']['business_name']=='Draft QA synthetic'
p={'summary':'Initial concept','items':[{'product_id':'moc','variant_id':'natural','quantity':1}], 'notes':'staff confidential','draft':True}
r=req(staff,'POST',admin+'/proposal',p);draft=r['proposals'][0];assert draft['status']=='draft' and draft['shared_at'] is None
assert req(customer,'GET',path)['proposals']==[];req(other,'GET',path,want=401)
r=req(staff,'POST',admin+'/proposal',{**p,'summary':'Updated private concept'});assert r['proposals'][0]['id']==draft['id']
r=req(staff,'POST',admin+'/proposal/'+draft['id']+'/share');assert r['proposals'][0]['status']=='shared'
r=req(customer,'GET',path);assert r['proposals'][0]['summary']=='Updated private concept' and 'notes' not in r['proposals'][0]
assert_owned_request_list(r['request'],'proposal_shared')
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
assert_owned_request_list(r['request'],'accepted')
assert not req(customer,'GET','/orders')
print('PASS Business Solutions private drafts, explicit share/issue, revisions preserve old history, acceptance not an Order')
print('PASS owned Business Solutions request list matches public request projection at submitted, shared and accepted stages')
