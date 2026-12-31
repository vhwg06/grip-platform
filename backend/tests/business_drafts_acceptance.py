"""B2B draft and publication gates on a fresh isolated loopback API."""
import os, json, http.cookiejar, urllib.request, urllib.error, urllib.parse, uuid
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

# Exact historical public snapshot equality, not Python's bool/int equivalence.
def exact_revision_json(current,original):
    if type(current) is not type(original):
        return False
    if isinstance(current,dict):
        return current.keys()==original.keys() and all(exact_revision_json(current[k],original[k]) for k in current)
    if isinstance(current,list):
        return len(current)==len(original) and all(exact_revision_json(a,b) for a,b in zip(current,original))
    return current==original

def known_revision_rows(detail,collection,identities):
    assert isinstance(detail,dict) and isinstance(detail.get(collection),list),'missing known public revision collection'
    rows=detail[collection]
    assert len(identities)==2 and all(isinstance(k,str) and k for k in identities) and len(set(identities))==2 and len(rows)==2,'expected two existing distinct revision records'
    mapped={}
    for item in rows:
        assert isinstance(item,dict) and isinstance(item.get('id'),str) and item['id'] and item['id'] not in mapped,'invalid public revision identity'
        mapped[item['id']]=item
    assert set(mapped)==set(identities),'public revision identities differ from existing fixture'
    return mapped

def assert_revision_snapshot(current,original,stable,status,quantity):
    assert isinstance(current,dict) and isinstance(original,dict) and all(k in current and k in original for k in stable),'missing documented public revision snapshot fields'
    assert current.get('status')==status,'public revision state differs from expected fixture'
    assert all(exact_revision_json(current[k],original[k]) for k in stable),'public revision purchase snapshot changed'
    lines=current['lines']
    assert isinstance(lines,list) and len(lines)==1 and isinstance(lines[0],dict),'missing original revision line fixture'
    line=lines[0]
    assert line.get('product_id')=='moc' and line.get('variant_id')=='natural' and type(line.get('quantity')) is int and line['quantity']==quantity,'public revision line differs from known fixture'

def read_owned_revision_detail():
    request_id=row.get('id')
    try:
        known_id=isinstance(request_id,str) and str(uuid.UUID(request_id))==request_id
    except (ValueError,TypeError):
        known_id=False
    assert known_id and path=='/business/requests/'+request_id,'missing original owned request fixture identity'
    # Same existing owner's no-follow reader; the request target uses only
    # this fixture's originally created request, never inferred identifiers.
    reader=owned_list_reader()
    url=base+path
    request=urllib.request.Request(url,method='GET',headers={'Accept':'application/json'})
    try:
        with reader.open(request,timeout=15) as res:
            status=res.status
            same_target=res.geturl()==url
            body=res.read(65537)
    except urllib.error.HTTPError as exc:
        status=exc.code
        exc.close()
        raise AssertionError('owned revision read HTTP status '+str(status)) from None
    except Exception:
        raise AssertionError('owned revision read failed') from None
    assert status==200 and same_target,'owned revision read unexpected response'
    assert len(body)<=65536,'owned revision read exceeds fixture response bound'
    try:
        detail=json.loads(body)
    except (ValueError,RecursionError):
        raise AssertionError('owned revision read invalid JSON') from None
    return request_id,detail

def assert_shared_revision_readback(old_proposal,old_quote,new_proposal_id,shared):
    request_id,detail=read_owned_revision_detail()
    assert isinstance(detail,dict) and isinstance(detail.get('request'),dict) and isinstance(shared,dict) and isinstance(shared.get('request'),dict),'missing owned shared revision projection'
    current_req=detail['request']
    request_fields=('id','business_id','owner_id','request_type')
    assert all(k in current_req and k in row and k in shared['request'] and exact_revision_json(current_req[k],row[k]) and exact_revision_json(current_req[k],shared['request'][k]) for k in request_fields),'owned shared revision request context differs'
    assert current_req['id']==request_id and current_req['business_id']==org['id'] and current_req.get('status')=='proposal_shared' and shared['request'].get('status')=='proposal_shared','owned shared revision stage differs from existing fixture'
    proposal_ids=(old_proposal['id'],new_proposal_id)
    proposals=known_revision_rows(detail,'proposals',proposal_ids)
    shared_proposals=known_revision_rows(shared,'proposals',proposal_ids)
    assert all('notes' not in p for p in proposals.values()),'owned shared revision exposed private proposal notes'
    proposal_fields=('id','request_id','version','summary','lines','created_at','shared_at')
    quote_fields=('id','request_id','proposal_id','business_id','lines','total_vnd','valid_until','created_at','issued_at')
    assert type(old_proposal.get('version')) is int and old_proposal['version']==1 and old_proposal.get('status')=='shared' and old_quote.get('status')=='issued','missing original public shared and issued revision fixture'
    current_proposal=shared_proposals[new_proposal_id]
    assert type(current_proposal.get('version')) is int and current_proposal['version']==2 and current_proposal.get('status')=='shared','missing second shared proposal fixture'
    assert_revision_snapshot(proposals[proposal_ids[0]],old_proposal,proposal_fields,'superseded',1)
    assert_revision_snapshot(proposals[new_proposal_id],current_proposal,proposal_fields,'shared',2)
    assert all(p.get('request_id')==request_id for p in proposals.values()),'owned shared proposal request relation differs'
    # Before q2 is issued, the only public quotation is q1; its known
    # immutable snapshot refers to superseded p1, not the sole shared p2.
    quotes=detail.get('quotations')
    assert isinstance(quotes,list) and len(quotes)==1 and isinstance(quotes[0],dict),'expected singleton previous public quotation'
    previous=quotes[0]
    assert isinstance(old_quote.get('id'),str) and old_quote['id'] and previous.get('id')==old_quote['id'],'missing known previous public quotation identity'
    assert_revision_snapshot(previous,old_quote,quote_fields,'superseded',1)
    assert previous['request_id']==request_id and previous['business_id']==org['id'] and previous['proposal_id']==proposal_ids[0] and previous['proposal_id']!=new_proposal_id,'previous quotation relation differs from superseded proposal fixture'
    assert type(previous['total_vnd']) is int and previous['total_vnd']>=0,'previous public quotation total missing or invalid'
    assert 'handoff' in detail and detail['handoff'] is None,'unexpected handoff for shared proposal before quotation issue'

def assert_accepted_revision_readback(old_proposal,old_quote,new_proposal_id,new_issued_quote,accepted):
    request_id,detail=read_owned_revision_detail()
    assert isinstance(detail,dict) and isinstance(detail.get('request'),dict) and isinstance(accepted.get('request'),dict),'missing owned accepted request projection'
    current_req=detail['request']
    assert current_req.get('id')==request_id and current_req.get('business_id')==org['id'] and current_req.get('status')=='accepted','owned accepted request projection differs'
    request_fields=('id','business_id','owner_id','request_type','status')
    assert all(k in current_req and k in accepted['request'] and exact_revision_json(current_req[k],accepted['request'][k]) for k in request_fields),'owned request context differs from existing public accepted response'
    proposal_ids=(old_proposal['id'],new_proposal_id)
    quote_ids=(old_quote['id'],new_issued_quote['id'])
    proposals=known_revision_rows(detail,'proposals',proposal_ids)
    accepted_proposals=known_revision_rows(accepted,'proposals',proposal_ids)
    quotes=known_revision_rows(detail,'quotations',quote_ids)
    accepted_quotes=known_revision_rows(accepted,'quotations',quote_ids)
    assert all('notes' not in p for p in proposals.values()),'owned revision read exposed private proposal notes'
    proposal_fields=('id','request_id','version','summary','lines','created_at','shared_at')
    quote_fields=('id','request_id','proposal_id','business_id','lines','total_vnd','valid_until','created_at','issued_at')
    assert type(old_proposal.get('version')) is int and old_proposal['version']==1 and old_proposal.get('status')=='shared' and old_quote.get('status')=='issued','missing original public shared and issued revision fixture'
    assert old_quote.get('proposal_id')==proposal_ids[0] and new_issued_quote.get('proposal_id')==proposal_ids[1] and new_issued_quote.get('status')=='issued','issued quote fixture proposal relation differs'
    assert type(proposals[proposal_ids[1]].get('version')) is int and proposals[proposal_ids[1]]['version']==2,'expected second accepted proposal version'
    assert_revision_snapshot(proposals[proposal_ids[0]],old_proposal,proposal_fields,'superseded',1)
    assert_revision_snapshot(proposals[proposal_ids[1]],accepted_proposals[proposal_ids[1]],proposal_fields,'accepted',2)
    assert_revision_snapshot(quotes[quote_ids[0]],old_quote,quote_fields,'superseded',1)
    assert_revision_snapshot(quotes[quote_ids[1]],new_issued_quote,quote_fields,'accepted',2)
    assert_revision_snapshot(quotes[quote_ids[1]],accepted_quotes[quote_ids[1]],quote_fields,'accepted',2)
    for p in proposals.values():
        assert p.get('request_id')==request_id,'public proposal request relation differs'
    for q in quotes.values():
        assert q.get('request_id')==request_id and q.get('business_id')==org['id'],'public quote request or business relation differs'
        assert type(q['total_vnd']) is int and q['total_vnd']>=0,'public quote total missing or invalid'
    handoff=detail.get('handoff')
    prior_handoff=accepted.get('handoff')
    handoff_fields=('id','request_id','business_id','proposal_id','quotation_id','order_id')
    assert isinstance(handoff,dict) and isinstance(prior_handoff,dict) and all(k in handoff and k in prior_handoff for k in handoff_fields),'missing accepted handoff projection'
    assert isinstance(handoff['id'],str) and handoff['id'] and all(exact_revision_json(handoff[k],prior_handoff[k]) for k in handoff_fields),'owned handoff differs from existing accepted response'
    assert handoff['request_id']==request_id and handoff['business_id']==org['id'] and handoff['proposal_id']==proposal_ids[1] and handoff['quotation_id']==quote_ids[1] and handoff['order_id'] is None,'owned handoff does not reference the accepted revision without order'

assert_owned_request_list(row,'submitted')
assert req(staff,'GET',admin)['request']['business_name']=='Draft QA synthetic'
p={'summary':'Initial concept','items':[{'product_id':'moc','variant_id':'natural','quantity':1}], 'notes':'staff confidential','draft':True}
r=req(staff,'POST',admin+'/proposal',p);draft=r['proposals'][0];assert draft['status']=='draft' and draft['shared_at'] is None
assert req(customer,'GET',path)['proposals']==[];req(other,'GET',path,want=401)
r=req(staff,'POST',admin+'/proposal',{**p,'summary':'Updated private concept'});assert r['proposals'][0]['id']==draft['id']
r=req(staff,'POST',admin+'/proposal/'+draft['id']+'/share');assert r['proposals'][0]['status']=='shared'
r=req(customer,'GET',path);assert r['proposals'][0]['summary']=='Updated private concept' and 'notes' not in r['proposals'][0]
assert len(r['proposals'])==1 and r['proposals'][0]['id']==draft['id'],'missing original public proposal fixture'
old_public_proposal=r['proposals'][0]
assert_owned_request_list(r['request'],'proposal_shared')
req(staff,'POST',admin+'/proposal/'+draft['id']+'/share',want=409)
r=req(staff,'POST',admin+'/quotation',{'proposal_id':draft['id'],'draft':True});q=r['quotations'][0]
assert q['status']=='draft';assert not req(customer,'GET',path)['quotations']
req(customer,'POST',path+'/accept',{'quotation_id':q['id']},409)
r=req(staff,'POST',admin+'/quotation/'+q['id']+'/issue');assert r['quotations'][0]['status']=='issued'
r=req(customer,'GET',path);assert r['quotations'][0]['id']==q['id']
assert len(r['quotations'])==1,'missing original public quotation fixture'
old_public_quote=r['quotations'][0]
req(customer,'POST',path+'/revisions',{'note':'Need two benches'})
assert req(customer,'GET',path)['proposals'][0]['version']==1
p['items'][0]['quantity']=2
r=req(staff,'POST',admin+'/proposal',p);nextp=r['proposals'][-1];assert nextp['id']!=draft['id'] and nextp['version']==2
assert len(req(customer,'GET',path)['proposals'])==1
r=req(staff,'POST',admin+'/proposal/'+nextp['id']+'/share');assert r['proposals'][0]['status']=='superseded'
assert_shared_revision_readback(old_public_proposal,old_public_quote,nextp['id'],r)
print('PASS owned Business request midpoint preserves previous quote and exposes sole shared proposal without current quotation or handoff')
q2=req(staff,'POST',admin+'/quotation',{'proposal_id':nextp['id']})['quotations'][-1]
r=req(customer,'POST',path+'/accept',{'quotation_id':q2['id']});assert r['handoff']['order_id'] is None
assert_owned_request_list(r['request'],'accepted')
assert_accepted_revision_readback(old_public_proposal,old_public_quote,nextp['id'],q2,r)
assert not req(customer,'GET','/orders')
print('PASS owned accepted Business request detail preserves superseded proposal and issued quote snapshots and current handoff without order')
print('PASS Business Solutions private drafts, explicit share/issue, revisions preserve old history, acceptance not an Order')
print('PASS owned Business Solutions request list matches public request projection at submitted, shared and accepted stages')
