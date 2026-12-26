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
assert sum(v['primary'] for v in req(owner,'GET','/me/addresses'))==1
req(member,'PUT','/me/addresses/'+a['id'],addr,404)
req(owner,'DELETE','/me/addresses/'+b['id'],want=204)
assert not any(v['primary'] for v in req(owner,'GET','/me/addresses'))
passed('A1 profile, scoped addresses, single default, explicit no-default state')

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
assert req(owner,'GET',ep)[0]['is_default']
req(owner,'DELETE',ep+'/default',want=409)
req(owner,'PUT',ep+'/default/items/moc?variant_id=dark',want=204)
dt=req(owner,'PUT',ep+'/default/share',{'enabled':True})['share_ref']
shared=req(public,'GET','/engagement/shared/'+dt)['selections'];assert shared==[{'product_id':'moc','variant_id':'dark'}]
req(owner,'DELETE',ep+'/default/items/moc?variant_id=dark',want=204)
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
copy=req(member,'POST',s+'/copy',{'name':'Independent copy'},201)
req(owner,'DELETE',l+'/items/moc?variant_id=dark',want=204)
req(owner,'PUT',l+'/share',{'enabled':False})
req(public,'GET',s,want=404)
assert len(next(ll for ll in req(member,'GET',ep) if ll['id']==copy['id'])['selections'])==2
req(owner,'DELETE',l,want=204)
passed('E1 named/default lists, variant dedup, scoped editing, share/revoke, independent copy')

rp='/engagement/products/moc'; review={'rating':4,'title':'Solid','body':'Works in our sample office.'}
req(public,'POST',rp+'/reviews',review,401)
assert not req(member,'GET',rp+'/eligibility')['eligible']
req(member,'POST',rp+'/reviews',review,409)
opt=next(x for x in req(owner,'GET','/checkout/options?zone=HCM')['options'] if x['id']=='hcm-delivery')
items=[{'product_id':'moc','variant_id':'natural','quantity':1}]
q=req(owner,'POST','/checkout/quote',{'items':items,'zone':'HCM','option_id':opt['id'],'slot':opt['slots'][0]})
order=req(owner,'POST','/orders',{'items':items,'quote_id':q['id'],'customer_name':'Synthetic buyer','phone':'0900000000','delivery_address':'Test studio','payment_method':'cod'},201,{'Idempotency-Key':str(uuid.uuid4())})
for state in ('confirmed','shipping','delivered'): req(staff,'PATCH','/admin/orders/'+order['id'],{'status':state})
assert req(owner,'GET',rp+'/eligibility')['eligible']
r=req(owner,'POST',rp+'/reviews',review,201)
assert r['state']=='pending' and req(public,'GET',rp+'/reviews')['count']==0
req(owner,'POST',rp+'/reviews',review,409)
queue=req(staff,'GET','/admin/engagement/reviews?state=pending&rating=4&q=Solid&product_id=moc')
assert len(queue)==1 and queue[0]['order_id']==order['id'] and queue[0]['owner_id']==owner_acc['id'] and queue[0]['verified_purchase']
assert not req(staff,'GET','/admin/engagement/reviews?state=pending&rating=1')
req(owner,'GET','/admin/engagement/reviews',want=401)
ad='/admin/engagement/reviews/'+r['id']
req(staff,'POST',ad+'/moderate',{'action':'approve'})
pub=req(public,'GET',rp+'/reviews'); assert pub['count']==1 and pub['average']==4 and pub['reviews'][0]['body']==review['body']
assert pub['reviews'][0]['verified_purchase'] and pub['reviews'][0]['author_display']
assert req(public,'GET',rp+'/reviews?offset=1&limit=1')['reviews']==[]
req(public,'GET',rp+'/reviews?limit=0',want=422)
req(staff,'POST',ad+'/moderate',{'action':'hide','reason':'off_topic'})
assert req(public,'GET',rp+'/reviews')['count']==0
assert [event['action'] for event in req(staff,'GET',ad+'/history')]==['approve','hide']
assert req(owner,'GET',rp+'/eligibility')['already_submitted']
passed('E2 delivered order eligibility, one review, moderation, public-only aggregate, audit')
