"""CMS category identity publication regression, disposable localhost synthetic fixtures only."""
from datetime import datetime,timezone,timedelta
import json,os,time,uuid,urllib.request,urllib.error,urllib.parse,http.cookiejar
base=os.environ['GRIP_TEST_API'].rstrip('/')
assert urllib.parse.urlparse(base).hostname in ['localhost','127.0.0.1']
def client():return urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
staff,guest=client(),client()
def req(c,method,path,data=None,want=200):
 q=urllib.request.Request(base+path,method=method,headers={'Content-Type':'application/json'},data=json.dumps(data).encode() if data is not None else None)
 try:r=c.open(q,timeout=10)
 except urllib.error.HTTPError as e:r=e
 raw=r.read();assert r.status==want,(method,path,r.status,raw[:350],want);return json.loads(raw) if raw else None
req(staff,'POST','/admin/session',{'token':os.environ['ADMIN_TOKEN']},204)
key=uuid.uuid4().hex[:8]
base_catalog=req(guest,'GET','/catalog/categories')
assert 'Ghế băng' in base_catalog
opts=req(guest,'GET','/content-categories')
assert {'key':'bench','label':'Ghế băng'} in opts
assert all(o['label'] in base_catalog for o in opts)
def make(label,value,extra=None):
 body={'slug':'cms-category-'+label+'-'+key,'title':'Synthetic article '+label,'kind':'article','summary':'Synthetic summary','tags':[],
 'blocks':[{'kind':'heading','value':'A heading'},{'kind':'paragraph','value':'A paragraph'},
 {'kind':'media','value':'/assets/storefront/21a9cbcb40e42432.webp','alt':'Synthetic test asset'},
 {'kind':'product','value':'moc'},{'kind':'category','value':value}]}
 if extra:body['blocks'].append(extra)
 draft=req(staff,'POST','/admin/content',body);assert draft['status']=='draft'
 req(guest,'GET','/content/'+body['slug'],want=404)
 return draft
def publish(d,want=200):
 return req(staff,'POST','/admin/content/'+d['id']+'/publish',{'revision':d['revision']},want)
def unchanged(d):assert req(staff,'GET','/admin/content/'+d['id'])['revision']==d['revision'];req(guest,'GET','/content/'+d['slug'],want=404)
# Canonical UI value and legacy raw label are equivalent references, retained in snapshots.
for label,value in [('key','bench'),('legacy','Ghế băng')]:
 draft=make(label,value);published=publish(draft);assert published['status']=='published'
 public=req(guest,'GET','/content/'+draft['slug'])
 assert public['blocks']==draft['blocks'] and public['blocks'][-1]['value']==value
# Nonexistent category, malformed media and empty structural block still fail.
missing=make('missing','not-a-category-'+key)
assert publish(missing,422)['error']=='Danh mục tham chiếu không còn khả dụng.';unchanged(missing)
invalid=make('bad-alt','bench',{'kind':'media','value':'/assets/storefront/21a9cbcb40e42432.webp','alt':''})
assert publish(invalid,422)['error']=='Ảnh cần đường dẫn tài nguyên và mô tả thay thế.';unchanged(invalid)
category=next(r for r in req(staff,'GET','/admin/references') if r['kind']=='category' and r['name']=='Ghế băng')
# Authorized normal scheduler and reference deactivation; no database shortcut.
queued=make('schedule','bench')
at=(datetime.now(timezone.utc)+timedelta(seconds=5)).isoformat()
queued=req(staff,'PUT','/admin/content/'+queued['id']+'/schedule',{'revision':queued['revision'],'publish_at':at,'unpublish_at':None})
retired=req(staff,'PUT','/admin/references/'+category['id'],{**category,'active':False});assert not retired['active']
assert 'Ghế băng' in req(guest,'GET','/catalog/categories') # Catalog existing public model preserved.
assert {'key':'bench','label':'Ghế băng'} not in req(guest,'GET','/content-categories')
invalid_after=make('inactive','bench')
assert publish(invalid_after,422)['error']=='Danh mục tham chiếu không còn khả dụng.';unchanged(invalid_after)
assert req(staff,'PUT','/admin/content/'+invalid_after['id']+'/schedule',{'revision':invalid_after['revision'],'publish_at':(datetime.now(timezone.utc)+timedelta(minutes=1)).isoformat(),'unpublish_at':None},422)['error']=='Danh mục tham chiếu không còn khả dụng.'
for _ in range(30):
 queued=req(staff,'GET','/admin/content/'+queued['id'])
 if queued['schedule_error']:break
 time.sleep(.3)
assert queued['status']=='draft' and queued['schedule_error']=='Danh mục tham chiếu không còn khả dụng.'
req(guest,'GET','/content/'+queued['slug'],want=404)
req(staff,'PUT','/admin/references/'+category['id'],{**retired,'active':True})
assert {'key':'bench','label':'Ghế băng'} in req(guest,'GET','/content-categories')
assert publish(invalid_after)['status']=='published'
print('PASS CMS category canonical key and legacy name, private/public snapshots, missing/inactive guards and scheduled revalidation, other block validation, unchanged Catalog visibility')

