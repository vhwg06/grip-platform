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
# CNT-PUB-008: separately exercise the due-time failure with a live immutable snapshot.
# Original public article deliberately has no reference to the category we retire.
old_doc={'slug':'cms-category-live-schedule-'+key,'title':'Synthetic published original','kind':'article','summary':'Original published summary','tags':[],
 'blocks':[{'kind':'heading','value':'Original heading'},{'kind':'paragraph','value':'Original published body'}]}
live=publish(req(staff,'POST','/admin/content',old_doc))
assert live['status']=='published' and not live['has_draft_changes']
live_target='/admin/content/'+live['id'];live_public='/content/'+live['slug']
old_public=req(guest,'GET',live_public)
def live_discovery():
 rows=[r for r in req(guest,'GET','/content') if r['id']==live['id']]
 assert len(rows)==1
 return rows[0]
old_discovery=live_discovery()
assert old_public['title']==old_doc['title'] and old_public['blocks']==old_doc['blocks']
working={**old_doc,'title':'Synthetic scheduled replacement','summary':'Replacement should never become live',
 'blocks':[{'kind':'heading','value':'Replacement heading'},{'kind':'category','value':'bench'}]}
changed=req(staff,'PUT',live_target,{**working,'revision':live['revision']})
assert changed['status']=='published' and changed['has_draft_changes']
assert changed['title']==working['title'] and changed['blocks']==working['blocks']
assert req(guest,'GET',live_public)==old_public and live_discovery()==old_discovery
# Authorized normal scheduler and reference deactivation; no database shortcut.
queued=make('schedule','bench')
due=datetime.now(timezone.utc)+timedelta(seconds=6)
at=due.isoformat()
queued=req(staff,'PUT','/admin/content/'+queued['id']+'/schedule',{'revision':queued['revision'],'publish_at':at,'unpublish_at':None})
live_queued=req(staff,'PUT',live_target+'/schedule',{'revision':changed['revision'],'publish_at':at,'unpublish_at':None})
assert live_queued['status']=='published' and live_queued['has_draft_changes'] and live_queued['publish_at'] and not live_queued['schedule_error']
assert req(guest,'GET',live_public)==old_public and live_discovery()==old_discovery
retired=req(staff,'PUT','/admin/references/'+category['id'],{**category,'active':False});assert not retired['active']
assert datetime.now(timezone.utc)<due,'category must be invalidated before scheduled publication becomes due'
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
# The same due-time execution must fail for the published article; old public state must not change.
failed=req(staff,'GET',live_target)
assert failed['status']=='published' and failed['has_draft_changes']
assert failed['revision']==live_queued['revision']+1 and failed['schedule_error']=='Danh mục tham chiếu không còn khả dụng.'
assert failed['publish_at'] is None and failed['unpublish_at'] is None and failed['schedule_timezone'] is None
assert failed['title']==working['title'] and failed['blocks']==working['blocks']
assert failed['live_order_at']==live['live_order_at'] and failed['featured_rank']==live['featured_rank']
staff_rows=[r for r in req(staff,'GET','/admin/content') if r['id']==live['id']]
assert staff_rows==[failed], 'staff inventory must expose the same failed schedule'
assert req(guest,'GET',live_public)==old_public and live_discovery()==old_discovery
req(staff,'PUT','/admin/references/'+category['id'],{**retired,'active':True})
assert {'key':'bench','label':'Ghế băng'} in req(guest,'GET','/content-categories')
# Restoring eligibility must not silently retry the failed publication.
assert req(staff,'GET',live_target)==failed
assert req(guest,'GET',live_public)==old_public and live_discovery()==old_discovery
assert publish(invalid_after)['status']=='published'
print('PASS CNT-PUB-008 due-time invalid reference: admin error retained, prior public detail/discovery immutable, no automatic retry after eligibility restored',flush=True)
print('PASS CMS category canonical key and legacy name, private/public snapshots, missing/inactive guards and scheduled revalidation, other block validation, unchanged Catalog visibility')

