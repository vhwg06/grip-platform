"""Account/membership/engagement acceptance on a fresh loopback GRIP test stack."""
import http.cookiejar
import json
import os
import secrets
import subprocess
import urllib.error
import urllib.parse
import urllib.request
import uuid

base = os.environ['GRIP_TEST_API'].rstrip('/')
db = urllib.parse.urlsplit(os.environ['DATABASE_URL'])
assert urllib.parse.urlsplit(base).hostname in ('127.0.0.1', 'localhost')
assert db.hostname in ('127.0.0.1', 'localhost') and db.path.endswith('_test')

def client():
    return urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

def req(client, method, path, payload=None, want=200, headers=None):
    headers = {'Accept':'application/json', **(headers or {})}
    if payload is not None: headers['Content-Type']='application/json'
    request=urllib.request.Request(base+path, method=method, headers=headers, data=None if payload is None else json.dumps(payload).encode())
    try: result=client.open(request, timeout=10)
    except urllib.error.HTTPError as exc: result=exc
    assert result.status==want, (method, path, result.status, want)
    data=result.read()
    return json.loads(data) if data else None

# Only the two existing own-address reads in A1 use this scoped reader.
class OwnedAddressNoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def assert_owned_addresses(owner, expected):
    try:
        parts=urllib.parse.urlsplit(base)
        loopback=(parts.scheme=='http' and parts.hostname in ('127.0.0.1','localhost')
                  and parts.username is None and parts.password is None
                  and parts.port is not None and 1<=parts.port<=65535
                  and parts.path=='/api/v1' and not parts.query and not parts.fragment)
    except ValueError:
        loopback=False
    assert loopback, 'owned address read requires exact loopback API base'
    owner_processors=[h for h in owner.handlers if isinstance(h,urllib.request.HTTPCookieProcessor)]
    assert len(owner_processors)==1, 'missing existing owner session processor'
    reader=urllib.request.build_opener(urllib.request.ProxyHandler({}),
        urllib.request.HTTPCookieProcessor(owner_processors[0].cookiejar),OwnedAddressNoRedirect())
    url=base+'/me/addresses'
    request=urllib.request.Request(url,method='GET',headers={'Accept':'application/json'})
    try:
        with reader.open(request,timeout=10) as res:
            status=res.status
            same_target=res.geturl()==url
            body=res.read(65537)
    except urllib.error.HTTPError as exc:
        status=exc.code
        exc.close()
        raise AssertionError('owned address read HTTP status '+str(status)) from None
    except Exception:
        raise AssertionError('owned address read failed') from None
    assert status==200 and same_target, 'owned address read unexpected response'
    assert len(body)<=65536, 'owned address read exceeds fixture response bound'
    try:
        listed=json.loads(body)
    except ValueError:
        raise AssertionError('owned address read invalid JSON') from None
    assert isinstance(listed,list) and len(listed)==len(expected), 'owned address read unexpected fixture row count'
    fields={'id','label','contact','address','primary'}
    by_id={}
    for item in listed:
        assert isinstance(item,dict) and set(item)==fields, 'owned address read differs from documented DTO'
        assert isinstance(item['id'],str) and item['id'] and item['id'] not in by_id, 'owned address read invalid or duplicate identity'
        assert type(item['primary']) is bool, 'owned address read invalid primary field'
        by_id[item['id']]=item
    # No assumption about presentation order; exact current fixture identities
    # and canonical address values are the readback contract.
    assert by_id==expected, 'owned address read current projection mismatch'

def passed(title): print('PASS',title,flush=True)
owner, member, public, staff = (client() for _ in range(4))
pwd=os.environ['GRIP_TEST_PASSWORD']
owner_acc=req(owner,'POST','/auth/login',{'email':os.environ['GRIP_TEST_EMAIL'],'password':pwd})
member_email='member-'+uuid.uuid4().hex+'@example.test'
member_pwd=secrets.token_urlsafe(24)
subprocess.run([os.environ['GRIP_PROVISION_BIN'],member_email,'Synthetic member'], input=member_pwd.encode(),stdout=subprocess.DEVNULL,check=True)
member_acc=req(member,'POST','/auth/login',{'email':member_email,'password':member_pwd})
req(staff,'POST','/admin/session',{'token':os.environ['ADMIN_TOKEN']},204)
req(owner,'PATCH','/me/profile',{'display_name':'Studio buyer','phone':'0900000000'})
assert req(owner,'GET','/me/profile')['display_name']=='Studio buyer'
addr={'label':'Studio','contact':'Synthetic','address':'123 Sample','primary':True}
a=req(owner,'POST','/me/addresses',addr,201); b=req(owner,'POST','/me/addresses',{**addr,'label':'Office'},201)
assert isinstance(a,dict) and isinstance(b,dict) and all(
    isinstance(v.get('id'),str) and v['id'] for v in (a,b)
) and a['id']!=b['id'], 'missing distinct existing synthetic address fixture identities'
expected_a={'id':a['id'],'label':addr['label'],'contact':addr['contact'],'address':addr['address'],'primary':False}
expected_b={**expected_a,'id':b['id'],'label':'Office','primary':True}
assert_owned_addresses(owner,{a['id']:expected_a,b['id']:expected_b})
req(member,'PUT','/me/addresses/'+a['id'],addr,404)
req(owner,'DELETE','/me/addresses/'+b['id'],want=204)
assert_owned_addresses(owner,{a['id']:expected_a})
passed('A1 profile, scoped addresses, single default, explicit no-default state')
passed('A1 exact owned saved-address DTO readback, distinct current identities and unchanged survivor without default')

bp='/membership/businesses'
org=req(owner,'POST',bp,{'name':'Synthetic team'},201)
b=bp+'/'+org['id']; assert req(owner,'GET',b)['business']['role']=='owner'
req(member,'GET',b,want=404)
inv=req(owner,'POST',b+'/invitations',{'email':member_email,'role':'member'},201)
assert req(member,'GET','/membership/invitations')[0]['id']==inv['id'] and inv['business_name']=='Synthetic team'
req(member,'POST','/membership/invitations/'+inv['id'],{'accept':True},204)
req(member,'PATCH',b,{'name':'Member may not edit'},403)
req(owner,'PATCH',b+'/members/'+member_acc['id'],{'role':'admin'},204)
req(member,'PATCH',b,{'name':'Renamed team'},204)
req(owner,'DELETE',b+'/members/'+owner_acc['id'],want=409)
req(owner,'POST',b+'/transfer',{'account_id':member_acc['id'],'confirm':False},422)
req(owner,'POST',b+'/transfer',{'account_id':member_acc['id'],'confirm':True},204)
assert req(owner,'GET',b)['business']['role']=='admin'
assert [m['role'] for m in req(member,'GET',b)['members']].count('owner')==1
req(owner,'POST',b+'/deactivate',{'accept':True},403)
req(member,'POST',b+'/deactivate',{'accept':True},204)
req(member,'PATCH',b,{'name':'Inactive'},409)
assert req(staff,'GET','/admin'+b)['business']['status']=='inactive'
passed('M1 invitations, roles, explicit transfer, owner invariant, active/inactive, read-only operator inspection')

ep='/engagement/lists'

# Existing active synthetic share references only. Their values never appear in
# any added assertion, URL diagnostic, response diagnostic or PASS marker.
class ActiveShareNoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return None
def read_active_shared(ref):
    try:
        parts=urllib.parse.urlsplit(base)
        loopback=(parts.scheme=='http' and parts.hostname in ('127.0.0.1','localhost')
                  and parts.username is None and parts.password is None
                  and parts.port is not None and 1<=parts.port<=65535
                  and parts.path=='/api/v1' and not parts.query and not parts.fragment)
        reference_ok=isinstance(ref,str) and str(uuid.UUID(ref))==ref
    except (ValueError,TypeError,AttributeError):
        loopback=False;reference_ok=False
    assert loopback and reference_ok,'active shared fixture requires exact loopback and a valid existing reference'
    reader=urllib.request.build_opener(urllib.request.ProxyHandler({}),ActiveShareNoRedirect())
    url=base+'/engagement/shared/'+ref
    try:
        request=urllib.request.Request(url,method='GET',headers={'Accept':'application/json'})
        with reader.open(request,timeout=10) as response:
            status=response.status
            same_target=response.geturl()==url
            data=response.read(32769)
    except urllib.error.HTTPError as exc:
        exc.close()
        raise AssertionError('active shared fixture read returned unexpected HTTP status') from None
    except Exception:
        raise AssertionError('active shared fixture read failed') from None
    assert status==200 and same_target,'active shared fixture unexpected response'
    assert len(data)<=32768,'active shared fixture exceeds bounded response'
    try:
        result=json.loads(data)
    except Exception:
        raise AssertionError('active shared fixture invalid JSON') from None
    return result
def assert_active_shared_projection(data,name,expected):
    assert isinstance(data,dict) and set(data)=={'name','selections'},'active shared fixture does not match public projection'
    assert data['name']==name,'active shared fixture name mismatch'
    rows=data['selections']
    assert isinstance(rows,list) and len(rows)==len(expected),'active shared fixture selection count mismatch'
    assert all(isinstance(row,dict) and set(row)=={'product_id','variant_id'} and isinstance(row['product_id'],str) and isinstance(row['variant_id'],str) for row in rows),'active shared fixture selection shape mismatch'
    actual={(row['product_id'],row['variant_id']) for row in rows}
    assert len(actual)==len(rows) and actual==expected,'active shared fixture expected current selection membership mismatch'

assert req(owner,'GET',ep)[0]['is_default']
req(owner,'DELETE',ep+'/default',want=409)
req(owner,'PUT',ep+'/default/items/moc?variant_id=dark',want=204)
dt=req(owner,'PUT',ep+'/default/share',{'enabled':True})['share_ref']
shared=req(public,'GET','/engagement/shared/'+dt)['selections'];assert shared==[{'product_id':'moc','variant_id':'dark'}]
req(owner,'DELETE',ep+'/default/items/moc?variant_id=dark',want=204)
assert_active_shared_projection(read_active_shared(dt),'Đã lưu',set())
req(owner,'PUT',ep+'/default/share',{'enabled':False})
ls=req(owner,'POST',ep,{'name':'Office chairs'},201); l=ep+'/'+ls['id']
req(owner,'PUT',l+'/items/moc?variant_id=natural',want=204)
req(owner,'PUT',l+'/items/moc?variant_id=natural',want=204)
req(owner,'PUT',l+'/items/moc?variant_id=dark',want=204)
req(member,'PATCH',l,{'name':'Wrong owner'},404)
token=req(owner,'PUT',l+'/share',{'enabled':True})['share_ref']
s='/engagement/shared/'+token
projection=req(public,'GET',s)
assert set(projection)=={'name','selections'} and len(projection['selections'])==2
expected_shared_pairs={('moc','natural'),('moc','dark')}
assert_active_shared_projection(projection,'Office chairs',expected_shared_pairs)
copy=req(member,'POST',s+'/copy',{'name':'Independent copy'},201)
assert_active_shared_projection(read_active_shared(token),'Office chairs',expected_shared_pairs)
req(owner,'DELETE',l+'/items/moc?variant_id=dark',want=204)
assert_active_shared_projection(read_active_shared(token),'Office chairs',{('moc','natural')})
req(owner,'PUT',l+'/share',{'enabled':False})
req(public,'GET',s,want=404)
assert len(next(ll for ll in req(member,'GET',ep) if ll['id']==copy['id'])['selections'])==2
req(owner,'DELETE',l,want=204)
passed('E1 named/default lists, variant dedup, scoped editing, share/revoke, independent copy')
passed('E1 active public shared membership: default removal yields empty list, independent recipient copy leaves source unchanged, named owner removal yields exact remaining selection before existing revoke')

rp='/engagement/products/moc'; review={'rating':4,'title':'Solid','body':'Works in our sample office.'}

# Separate anonymous review-list observations on the already-created E2 fixture.
# Only one model and one-page-size window is in scope; no additional writes or actors.
class PublicReviewNoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return None
def read_public_review_page(offset):
    assert type(offset) is int and offset in (0,1), 'unexpected review page in the bounded fixture'
    try:
        parts=urllib.parse.urlsplit(base)
        loopback=(parts.scheme=='http' and parts.hostname in ('127.0.0.1','localhost')
                  and parts.username is None and parts.password is None
                  and parts.port is not None and 1<=parts.port<=65535
                  and parts.path=='/api/v1' and not parts.query and not parts.fragment)
    except ValueError:
        loopback=False
    assert loopback,'public review read requires exact loopback API base'
    reader=urllib.request.build_opener(urllib.request.ProxyHandler({}),PublicReviewNoRedirect())
    url=base+'/engagement/products/moc/reviews?offset='+str(offset)+'&limit=1'
    request=urllib.request.Request(url,method='GET',headers={'Accept':'application/json'})
    try:
        with reader.open(request,timeout=10) as response:
            status=response.status
            same_target=response.geturl()==url
            data=response.read(65537)
    except urllib.error.HTTPError as exc:
        status=exc.code
        exc.close()
        raise AssertionError('public review read HTTP status '+str(status)) from None
    except Exception:
        raise AssertionError('public review read failed') from None
    assert status==200 and same_target,'public review read unexpected response'
    assert len(data)<=65536,'public review read exceeds fixture response bound'
    try:
        page=json.loads(data)
    except (ValueError,UnicodeError):
        raise AssertionError('public review read invalid JSON') from None
    assert isinstance(page,dict) and isinstance(page.get('reviews'),list),'public review collection invalid shape'
    return page
def assert_public_review_page(offset,total,expected_id=None):
    from datetime import datetime
    page=read_public_review_page(offset)
    assert type(page.get('count')) is int and page['count']==total,'public review count differs from expected fixture visibility'
    assert 'average' in page,'public review average missing'
    if total==0:
        assert page['average'] is None,'empty public review collection must have null average'
    else:
        assert total==1 and type(page['average']) in (int,float) and page['average']==review['rating'],'published review aggregate differs from single fixture rating'
    assert 'next_offset' in page and page['next_offset'] is None,'single-review fixture must not advertise another page'
    assert isinstance(page.get('revision'),str) and page['revision'].strip(),'public review continuation revision missing'
    rows=page['reviews']
    published_at=None
    if expected_id is None:
        assert rows==[],'empty or terminal review page unexpectedly contains a row'
    else:
        assert total==1 and offset==0 and len(rows)==1 and isinstance(rows[0],dict),'expected single published review fixture missing'
        row=rows[0]
        assert row.get('id')==expected_id and row.get('product_id')=='moc','published review identity differs from fixture'
        assert type(row.get('rating')) is int and row['rating']==review['rating'],'published review rating differs from fixture'
        assert row.get('title')==review['title'] and row.get('body')==review['body'],'published review text differs from fixture'
        assert row.get('verified_purchase') is True and isinstance(row.get('author_display'),str) and row['author_display'].strip(),'published review lacks verified purchase or display author'
        published_at=row.get('published_at')
        assert isinstance(published_at,str) and published_at,'published review date missing'
        try:
            stamp=datetime.fromisoformat(published_at[:-1]+'+00:00' if published_at.endswith('Z') else published_at)
        except ValueError:
            raise AssertionError('published review date invalid') from None
        assert stamp.tzinfo is not None and stamp.utcoffset() is not None,'published review date lacks timezone'
    return page['revision'],published_at

req(public,'POST',rp+'/reviews',review,401)
assert not req(member,'GET',rp+'/eligibility')['eligible']
req(member,'POST',rp+'/reviews',review,409)
opt=next(x for x in req(owner,'GET','/checkout/options?zone=HCM')['options'] if x['id']=='hcm-delivery')
items=[{'product_id':'moc','variant_id':'natural','quantity':1}]
q=req(owner,'POST','/checkout/quote',{'items':items,'zone':'HCM','option_id':opt['id'],'slot':opt['slots'][0]})
order=req(owner,'POST','/orders',{'items':items,'quote_id':q['id'],'customer_name':'Synthetic buyer','phone':'0900000000','delivery_address':'Test studio','payment_method':'cod'},201,{'Idempotency-Key':str(uuid.uuid4())})
for state in ('confirmed','shipping','delivered'): req(staff,'PATCH','/admin/orders/'+order['id'],{'status':state})

# Canonical own-history on this existing singleton personal delivered fixture.
# No additional placement, actor, cursor probe or history mutation.
class OwnedHistoryNoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return None

def exact_history_json(current,placed):
    if type(current) is not type(placed):
        return False
    if isinstance(current,dict):
        return current.keys()==placed.keys() and all(exact_history_json(current[k],placed[k]) for k in current)
    if isinstance(current,list):
        return len(current)==len(placed) and all(exact_history_json(a,b) for a,b in zip(current,placed))
    return current==placed

def assert_owned_history_singleton(owner,placed):
    stable=('id','code','created_at','total_vnd','items')
    assert isinstance(placed,dict) and all(k in placed for k in stable),'missing original owned order fixture'
    assert all(isinstance(placed[k],str) and placed[k] for k in ('id','code','created_at')),'missing original order identity or date'
    assert type(placed['total_vnd']) is int and isinstance(placed['items'],list) and len(placed['items'])==1,'missing original one-line purchase projection'
    snapshot=placed.get('checkout_snapshot')
    assert isinstance(snapshot,dict) and isinstance(snapshot.get('fulfillment'),dict) and snapshot['fulfillment'].get('method')=='delivery','missing original accepted delivery fixture'
    try:
        parts=urllib.parse.urlsplit(base)
        loopback=(parts.scheme=='http' and parts.hostname in ('127.0.0.1','localhost')
                  and parts.username is None and parts.password is None
                  and parts.port is not None and 1<=parts.port<=65535
                  and parts.path=='/api/v1' and not parts.query and not parts.fragment)
    except ValueError:
        loopback=False
    assert loopback,'owned history read requires exact loopback API base'
    processors=[h for h in owner.handlers if isinstance(h,urllib.request.HTTPCookieProcessor)]
    assert len(processors)==1,'missing existing owner session processor'
    reader=urllib.request.build_opener(urllib.request.ProxyHandler({}),
        urllib.request.HTTPCookieProcessor(processors[0].cookiejar),OwnedHistoryNoRedirect())
    url=base+'/orders/page?limit=1'
    request=urllib.request.Request(url,method='GET',headers={'Accept':'application/json'})
    try:
        with reader.open(request,timeout=10) as response:
            status=response.status
            same_target=response.geturl()==url
            data=response.read(65537)
    except urllib.error.HTTPError as exc:
        status=exc.code
        exc.close()
        raise AssertionError('owned history read HTTP status '+str(status)) from None
    except Exception:
        raise AssertionError('owned history read failed') from None
    assert status==200 and same_target,'owned history read unexpected response'
    assert len(data)<=65536,'owned history read exceeds fixture response bound'
    try:
        page=json.loads(data)
    except (ValueError,RecursionError):
        raise AssertionError('owned history read invalid JSON') from None
    assert isinstance(page,dict) and set(page)=={'orders','next_cursor'},'owned history page invalid envelope'
    rows=page['orders']
    assert isinstance(rows,list) and len(rows)==1 and isinstance(rows[0],dict),'expected one existing owned order fixture row'
    assert page['next_cursor'] is None,'singleton fixture unexpectedly advertises continuation'
    current=rows[0]
    assert all(k in current for k in stable) and current.get('status')=='delivered','owned history lacks expected delivered list projection'
    assert all(exact_history_json(current[k],placed[k]) for k in stable),'owned history purchase projection differs from existing placed order'
    current_snapshot=current.get('checkout_snapshot')
    assert isinstance(current_snapshot,dict) and 'fulfillment' in current_snapshot,'owned history missing accepted fulfillment projection'
    assert exact_history_json(current_snapshot['fulfillment'],snapshot['fulfillment']),'owned history accepted fulfillment differs from placement'

assert_owned_history_singleton(owner,order)
passed('E2 owned canonical order-history singleton page, delivered projection, terminal no-next-cursor')

assert req(owner,'GET',rp+'/eligibility')['eligible']
r=req(owner,'POST',rp+'/reviews',review,201)
assert r['state']=='pending' and req(public,'GET',rp+'/reviews')['count']==0
pending_revision,_=assert_public_review_page(0,0)
req(owner,'POST',rp+'/reviews',review,409)
queue=req(staff,'GET','/admin/engagement/reviews?state=pending&rating=4&q=Solid&product_id=moc')
assert len(queue)==1 and queue[0]['order_id']==order['id'] and queue[0]['owner_id']==owner_acc['id'] and queue[0]['verified_purchase']
assert not req(staff,'GET','/admin/engagement/reviews?state=pending&rating=1')
req(owner,'GET','/admin/engagement/reviews',want=401)
ad='/admin/engagement/reviews/'+r['id']
req(staff,'POST',ad+'/moderate',{'action':'approve'})
pub=req(public,'GET',rp+'/reviews'); assert pub['count']==1 and pub['average']==4 and pub['reviews'][0]['body']==review['body']
assert pub['reviews'][0]['verified_purchase'] and pub['reviews'][0]['author_display']
published_revision,published_date=assert_public_review_page(0,1,r['id'])
assert published_revision!=pending_revision,'published review did not change public continuation revision'
repeat_revision,repeat_date=assert_public_review_page(0,1,r['id'])
terminal_revision,_=assert_public_review_page(1,1)
assert repeat_revision==terminal_revision==published_revision and repeat_date==published_date,'stable published review window changed revision or date'
assert req(public,'GET',rp+'/reviews?offset=1&limit=1')['reviews']==[]
req(public,'GET',rp+'/reviews?limit=0',want=422)
req(staff,'POST',ad+'/moderate',{'action':'hide','reason':'off_topic'})
assert req(public,'GET',rp+'/reviews')['count']==0
hidden_revision,_=assert_public_review_page(0,0)
assert hidden_revision!=published_revision,'hiding review did not change public continuation revision'
assert [event['action'] for event in req(staff,'GET',ad+'/history')]==['approve','hide']
assert req(owner,'GET',rp+'/eligibility')['already_submitted']
passed('E2 delivered order eligibility, one review, moderation, public-only aggregate, audit')
passed('E2 public review visibility: empty null aggregate, one published fixture projection, stable repeated/terminal page revision, visibility changes after approve/hide; no multi-populated-page claim')
