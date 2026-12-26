"""Individual staff credentials, roles, guarded operations and stale session revocation."""
import secrets,os,json,http.cookiejar,urllib.request,urllib.error
base=os.environ['GRIP_TEST_API'].rstrip('/')
assert base.startswith(('http://127.0.0.1:', 'http://localhost:'))
def browser():return urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
boot,admin,admin2,support,guest=browser(),browser(),browser(),browser(),browser()
def req(c,m,p,b=None,want=200):
    q=urllib.request.Request(base+p,None if b is None else json.dumps(b).encode(),{'Content-Type':'application/json'},method=m)
    try:r=c.open(q,timeout=15)
    except urllib.error.HTTPError as e:r=e
    raw=r.read();assert r.status==want,(m,p,r.status,raw[:220]);return json.loads(raw) if raw else None
req(boot,'POST','/admin/session',{'token':os.environ['ADMIN_TOKEN']},204)
req(guest,'GET','/admin/staff-principals',want=401)
def create(c,email,role):
    pwd=secrets.token_hex(20);p=req(c,'POST','/admin/staff-principals',{'email':email,'display_name':'QA staff','password':pwd,'role':role},201)
    assert 'password' not in p and 'password_hash' not in p
    return p,pwd
first,p1=create(boot,'first@example.test','admin')
req(admin,'POST','/admin/session',{'email':first['email'],'password':p1},204)
assert req(admin,'GET','/admin/session')['actor_id']==first['id']
path='/admin/staff-principals/'+first['id']
req(admin,'PATCH',path,{'revision':first['revision'],'active':False},409)
second,p2=create(admin,'second@example.test','admin')
helper,hs=create(admin,'helper@example.test','support')
req(support,'POST','/admin/session',{'email':helper['email'],'password':hs},204)
req(support,'GET','/admin/accounts');req(support,'GET','/admin/staff-principals',want=403);req(support,'GET','/admin/products',want=403)
req(admin2,'POST','/admin/session',{'email':second['email'],'password':p2},204)
edit=req(admin2,'PATCH',path,{'revision':first['revision'],'role':'support'})
req(admin,'GET','/admin/session',want=401);req(admin2,'PATCH',path,{'revision':first['revision'],'role':'admin'},409)
req(admin,'POST','/admin/session',{'email':first['email'],'password':p1},204)
assert req(admin,'GET','/admin/session')['role']=='support';req(admin,'GET','/admin/orders',want=403)
req(admin2,'PATCH',path,{'revision':edit['revision'],'active':False})
req(admin,'GET','/admin/session',want=401);req(admin,'POST','/admin/session',{'email':first['email'],'password':p1},401)
audit=req(admin2,'GET',path+'/audit');assert len(audit)==3 and audit[0]['actor']==second['id']
assert not any('hash' in str(x) or 'password' in str(x) for x in audit)
print('PASS named staff login, least privilege, last active admin, CAS, role & disable invalidation, private audit without hashes')
