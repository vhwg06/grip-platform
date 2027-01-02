"""Editorial SRS checks with synthetic documents against a fresh local test database only."""
from datetime import datetime,timezone,timedelta
import json,os,time,uuid,urllib.request,urllib.error,urllib.parse,http.cookiejar,struct,zlib
base=os.environ['GRIP_TEST_API'].rstrip('/')
assert urllib.parse.urlparse(base).hostname in ['localhost','127.0.0.1']
def client():return urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def req(c,method,path,data=None,expected=200):
 q=urllib.request.Request(base+path,method=method,headers={'Accept':'application/json',**({'Content-Type':'application/json'} if data is not None else {})},data=json.dumps(data).encode() if data is not None else None)
 try:r=c.open(q,timeout=8)
 except urllib.error.HTTPError as e:r=e
 raw=r.read();statuses=(expected,) if isinstance(expected,int) else expected
 assert r.status in statuses,(method,path,r.status,raw[:256],statuses)
 return json.loads(raw) if raw else None

# Public discovery is a separate observable surface from the detail route.
# These reads use existing lifecycle fixtures only: no new staff access or writes.
class DiscoveryNoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  raise AssertionError('Unexpected redirect from local public Content collection')
discovery_base=urllib.parse.urlsplit(base)
assert discovery_base.scheme=='http' and discovery_base.hostname in ['127.0.0.1','localhost'] and discovery_base.port
assert discovery_base.path=='/api/v1' and not any((discovery_base.username,discovery_base.password,discovery_base.query,discovery_base.fragment))
discovery_client=urllib.request.build_opener(urllib.request.ProxyHandler({}),DiscoveryNoRedirect())
def discovery_list():
 q=urllib.request.Request(base+'/content',method='GET',headers={'Accept':'application/json'})
 try:
  with discovery_client.open(q,timeout=8) as response:
   assert response.status==200,'Public Content collection did not return HTTP 200'
   payload=response.read(512*1024+1)
 except urllib.error.HTTPError as exc:
  raise AssertionError('Public Content collection returned unexpected HTTP status '+str(exc.code)) from None
 assert len(payload)<=512*1024,'Public Content collection exceeded bounded fixture payload'
 try: rows=json.loads(payload)
 except (ValueError,UnicodeError):raise AssertionError('Public Content collection did not return valid JSON') from None
 assert isinstance(rows,list) and len(rows)<=100,'Public Content collection did not match bounded fixture shape'
 assert all(isinstance(r,dict) and isinstance(r.get('id'),str) and r['id'] and isinstance(r.get('slug'),str) and r['slug'] for r in rows),'Public Content collection is missing item identity'
 assert len({r['id'] for r in rows})==len(rows) and len({r['slug'] for r in rows})==len(rows),'Public Content collection repeated identity'
 return rows
def assert_discovery(item_id,item_slug,expected=None,control=None,ranked=False):
 rows=discovery_list()
 matches=[r for r in rows if r['id']==item_id or r['slug']==item_slug]
 if expected is None:
  assert not matches,'Draft, unpublished or archived fixture appeared in public Content discovery'
 else:
  assert len(matches)==1 and matches[0]['id']==item_id and matches[0]['slug']==item_slug,'Published fixture missing or mismatched in public Content discovery'
  for field,value in expected.items():
   assert field in matches[0] and matches[0][field]==value,'Public Content discovery projection differs from expected fixture: '+field
 if control is not None:
  matches_control=[r for r in rows if r['id']==control['id'] or r['slug']==control['slug']]
  assert len(matches_control)==1 and matches_control[0]['id']==control['id'] and matches_control[0]['slug']==control['slug'],'Published related fixture control missing from public Content discovery'
  for field in ('title','kind','summary','tags','featured_rank'):
   assert field in matches_control[0] and matches_control[0][field]==control[field],'Published related fixture control projection changed: '+field
  if ranked:
   assert expected is not None and expected['featured_rank'] is not None and control['featured_rank'] is None
   assert rows.index(matches[0])<rows.index(matches_control[0]),'Featured fixture must precede the unranked published control'
def discovery_fields(document,rank=None):
 return {**{key:document[key] for key in ('title','kind','summary','tags')},'featured_rank':rank}

def raw(c,method,path,data=None,mime=None,expected=200):
 q=urllib.request.Request(base+path,method=method,headers={'Content-Type':mime} if mime else {},data=data)
 try:r=c.open(q,timeout=8)
 except urllib.error.HTTPError as e:r=e
 body=r.read()
 assert r.status in ((expected,) if isinstance(expected,int) else expected),(method,path,r.status,body[:100])
 return body,r.headers
def chunk(typ,b):return struct.pack('>I',len(b))+typ+b+struct.pack('>I',zlib.crc32(typ+b)&0xffffffff)
# Synthetic deterministic 300x300 RGB PNG, no copyrighted or personal material, >256 KiB encoded.
pixel=b''.join(b'\0'+bytes((j*31+i*17)%256 for j in range(900)) for i in range(300))
png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',300,300,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(pixel,0))+chunk(b'IEND',b'')
staff=client();public=client()
req(public,'GET','/admin/content',expected=(401,403))
req(staff,'POST','/admin/session',{'token':os.environ['ADMIN_TOKEN']},(200,204))
tag='Góc thử '+uuid.uuid4().hex[:8]
req(public,'POST','/admin/content/taxonomy',{'label':tag},(401,403))
assert tag in req(staff,'POST','/admin/content/taxonomy',{'label':tag})
req(staff,'POST','/admin/content/taxonomy',{'label':tag},409)
assert tag in req(public,'GET','/content-taxonomy')
raw(public,'POST','/admin/editorial-media',png,'image/png',(401,403))
raw(staff,'POST','/admin/editorial-media',b'not a real jpeg or png','image/png',422)
raw(staff,'POST','/admin/editorial-media',png,'image/jpeg',422)
media=json.loads(raw(staff,'POST','/admin/editorial-media',png,'image/png')[0])['value']
media_url='/content-media/'+media[6:]
assert raw(staff,'GET','/admin/editorial-media/'+media[6:])[0]==png
raw(public,'GET',media_url,expected=404)


slug='edition-'+uuid.uuid4().hex[:12]
doc={'title':'Bản thử nghiệm','slug':slug,'kind':'guide','summary':'Một quy trình được kiểm thử.','tags':['Phòng khách',tag],'blocks':[{'kind':'heading','value':'Bắt đầu'},{'kind':'product','value':'moc'},{'kind':'media','value':media,'alt':'Ảnh minh họa thử nghiệm'}]}
row=req(staff,'POST','/admin/content',doc); target='/admin/content/'+row['id']; detail='/content/'+slug
assert row['status']=='draft'

# CNT-ADM-EDT-002/003/004, CNT-PUB-001/002/004, CNT-MED-001,
# CNT-A11Y-001 and CNT-ARC-001/002: the editor's own saved document and
# owned synthetic media must read back exactly through ordinary staff GETs.
# The exact local API base was already validated by the discovery helper.
class StaffDetailNoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs):
  return None
editor_jar=next(h.cookiejar for h in staff.handlers if isinstance(h,urllib.request.HTTPCookieProcessor))
editor_read_client=urllib.request.build_opener(urllib.request.ProxyHandler({}),StaffDetailNoRedirect(),urllib.request.HTTPCookieProcessor(editor_jar))
owned_media_path='/admin/editorial-media/'+media[6:]
def own_editor_response(path,accept,limit):
 assert (path,accept,limit) in ((target,'application/json',64*1024),(owned_media_path,'image/png',512*1024)),'unexpected staff fixture projection'
 try:
  q=urllib.request.Request(base+path,method='GET',headers={'Accept':accept})
  with editor_read_client.open(q,timeout=8) as response:
   assert response.status==200,'staff fixture readback was not successful'
   payload=response.read(limit+1)
   assert len(payload)<=limit,'staff fixture readback exceeded the response cap'
   return payload,response.headers.get_content_type()
 except (urllib.error.URLError,OSError):
  raise AssertionError('staff fixture readback failed') from None

def assert_own_editor_document(ack,expected,status,dirty,rank):
 payload,mime=own_editor_response(target,'application/json',64*1024)
 assert mime=='application/json','staff fixture detail MIME mismatch'
 try: saved=json.loads(payload)
 except (ValueError,UnicodeError):raise AssertionError('staff fixture detail did not return valid JSON') from None
 assert isinstance(saved,dict),'staff fixture detail shape mismatch'
 assert saved['id']==ack['id'] and saved['revision']==ack['revision'],'staff fixture detail identity or revision mismatch'
 assert saved['status']==status and saved['has_draft_changes'] is dirty and saved['featured_rank']==rank,'staff fixture lifecycle or draft state mismatch'
 for field in ('slug','kind','title','summary','tags','blocks'):
  assert saved[field]==expected[field],'staff fixture working document mismatch: '+field
 for field in ('seo_title','seo_description'):
  assert saved[field]==expected.get(field,''),'staff fixture SEO default mismatch: '+field

assert_own_editor_document(row,doc,'draft',True,None)
req(staff,'POST','/admin/content',{**doc,'slug':slug+'-bad-tag','tags':['not approved']},422)

req(public,'GET',detail,expected=404)
assert_discovery(row['id'],slug)
assert req(staff,'GET',target)['title']==doc['title']
req(staff,'POST','/admin/content',doc,409)
req(staff,'PUT',target+'/feature',{'revision':row['revision'],'featured_rank':1},422)
row=req(staff,'POST',target+'/publish',{'revision':row['revision']});assert req(public,'GET',detail)['title']==doc['title']
assert_discovery(row['id'],slug,discovery_fields(doc))
assert raw(public,'GET',media_url)[0]==png
row=req(staff,'PUT',target+'/feature',{'revision':row['revision'],'featured_rank':2});assert req(public,'GET',detail)['featured_rank']==2
assert_own_editor_document(row,doc,'published',False,2)
related=req(staff,'POST','/admin/content',{**doc,'slug':slug+'-related','blocks':[{'kind':'related','value':row['id']}]})
related_target='/admin/content/'+related['id']
related=req(staff,'POST',related_target+'/publish',{'revision':related['revision']})
assert req(public,'GET','/content/'+related['slug'])['blocks'][0]['value']==row['id']
control={'id':related['id'],'slug':related['slug'],**discovery_fields(doc)}
assert_discovery(row['id'],slug,discovery_fields(doc,2),control,ranked=True)
related=req(staff,'PUT',related_target,{**doc,'slug':related['slug'],'blocks':[{'kind':'related','value':related['id']}],'revision':related['revision']})
req(staff,'POST',related_target+'/publish',{'revision':related['revision']},422)

invalid={**doc,'title':'Nội dung đang sửa','blocks':[{'kind':'product','value':'gone'}]}
row=req(staff,'PUT',target,{**invalid,'revision':row['revision']});assert row['has_draft_changes']
assert_own_editor_document(row,invalid,'published',True,2)
assert req(public,'GET',detail)['title']==doc['title']
assert_discovery(row['id'],slug,discovery_fields(doc,2),control,ranked=True)
req(staff,'POST',target+'/publish',{'revision':row['revision']},422);assert req(public,'GET',detail)['title']==doc['title']
assert_own_editor_document(row,invalid,'published',True,2)
owned_png,owned_mime=own_editor_response(owned_media_path,'image/png',512*1024)
assert owned_mime=='image/png' and owned_png==png,'staff fixture media bytes or MIME changed'
assert_discovery(row['id'],slug,discovery_fields(doc,2),control,ranked=True)
req(staff,'PUT',target,{**doc,'revision':row['revision']-1},409)
row=req(staff,'PUT',target,{**doc,'title':'Bản đã duyệt','revision':row['revision']})
row=req(staff,'POST',target+'/unpublish',{'revision':row['revision']});req(public,'GET',detail,expected=404);raw(public,'GET',media_url,expected=404)
assert_discovery(row['id'],slug,control=control)
when=lambda n:(datetime.now(timezone.utc)+timedelta(seconds=n)).isoformat()
req(staff,'PUT',target+'/schedule',{'revision':row['revision'],'publish_at':when(60),'unpublish_at':when(5)},422)
row=req(staff,'PUT',target+'/schedule',{'revision':row['revision'],'publish_at':when(30),'unpublish_at':None})
row=req(staff,'PUT',target+'/schedule',{'revision':row['revision'],'publish_at':None,'unpublish_at':None});assert not row['publish_at']
# Each schedule stores the document at scheduling, not a reference to future edits.
row=req(staff,'PUT',target+'/schedule',{'revision':row['revision'],'publish_at':when(2),'unpublish_at':None})
row=req(staff,'PUT',target,{**doc,'title':'Thay đổi chưa xuất bản','revision':row['revision']})
time.sleep(2.15)
assert req(public,'GET',detail)['title']=='Bản đã duyệt'
assert_discovery(row['id'],slug,discovery_fields({**doc,'title':'Bản đã duyệt'}),control)
row=req(staff,'GET',target);assert row['has_draft_changes']
assert_own_editor_document(row,{**doc,'title':'Thay đổi chưa xuất bản'},'published',True,None)
row=req(staff,'PUT',target+'/schedule',{'revision':row['revision'],'publish_at':None,'unpublish_at':when(2)})
time.sleep(2.15);req(public,'GET',detail,expected=404)
assert_discovery(row['id'],slug,control=control)
row=req(staff,'GET',target);assert row['status']=='unpublished'
row=req(staff,'POST',target+'/archive',{'revision':row['revision']});assert row['status']=='archived'
assert_own_editor_document(row,{**doc,'title':'Thay đổi chưa xuất bản'},'archived',True,None)
req(staff,'PUT',target,{**doc,'revision':row['revision']},409)
assert any(r['id']==row['id'] and r['status']=='archived' for r in req(staff,'GET','/admin/content'))
assert_discovery(row['id'],slug,control=control)
print('PASS own CMS staff detail: working revision and ordered blocks through existing lifecycle; unchanged owned synthetic media bytes and MIME.',flush=True)
print('PASS public Content discovery lifecycle: unique published identity, curated placement, unchanged live snapshot during invalid working edit, queued publication snapshot, draft/unpublished/archived exclusion with published control.')
print('PASS: guarded Content CMS; private draft; controlled taxonomy; bounded media upload and live-only media access; revision, unique slug; published snapshot; valid/invalid product and related references; curation; scheduled revisions + cancellation; expired visibility; non-destructive archive')

# CNT-BLK-003: pure block reordering on an isolated real Content item.
# Distinct values in repeated paragraph kinds catch order loss, kind-keyed
# collapsing, or duplicate synthesis. No other editorial fields are changed.
order_slug='block-order-'+uuid.uuid4().hex[:12]
original_blocks=[
 {'kind':'heading','value':'Reorder heading'},
 {'kind':'paragraph','value':'Distinct paragraph one'},
 {'kind':'callout','value':'Distinct callout'},
 {'kind':'paragraph','value':'Distinct paragraph two'},
 {'kind':'paragraph','value':'Distinct paragraph three'},
]
order_doc={'slug':order_slug,'kind':'article','title':'Synthetic block ordering',
 'summary':'Independent ordered composition fixture.','tags':[tag],
 'seo_title':'Synthetic ordering SEO','seo_description':'Synthetic ordering SEO summary.',
 'blocks':original_blocks}
order_created=req(staff,'POST','/admin/content',order_doc)
order_id=order_created['id'];order_target='/admin/content/'+order_id;order_detail='/content/'+order_slug
def order_staff_readback(ack):
 actual=req(staff,'GET',order_target)
 assert actual==ack
 rows=[r for r in req(staff,'GET','/admin/content') if r['id']==order_id or r['slug']==order_slug]
 assert rows==[ack]
def order_public_readback(expected):
 assert req(public,'GET',order_detail)==expected
 rows=[r for r in discovery_list() if r['id']==order_id or r['slug']==order_slug]
 assert rows==[expected]
assert order_created['status']=='draft' and order_created['has_draft_changes'] is True
assert all(order_created[k]==v for k,v in order_doc.items())
order_staff_readback(order_created)
req(public,'GET',order_detail,expected=404);assert_discovery(order_id,order_slug)
order_initial=req(staff,'POST',order_target+'/publish',{'revision':order_created['revision']})
assert order_initial['revision']==order_created['revision']+1 and order_initial['status']=='published' and order_initial['has_draft_changes'] is False
assert all(order_initial[k]==v for k,v in order_doc.items())
order_staff_readback(order_initial)
old_public={'id':order_id,**order_doc,'featured_rank':None}
order_public_readback(old_public)

permutation=[3,4,1,0,2]
assert sorted(permutation)==list(range(len(original_blocks))) and all(i!=j for i,j in enumerate(permutation))
reordered_blocks=[original_blocks[i] for i in permutation]
block_keys=lambda items:sorted(json.dumps(b,sort_keys=True,ensure_ascii=False) for b in items)
assert reordered_blocks!=original_blocks and block_keys(reordered_blocks)==block_keys(original_blocks)
changed_order_doc={**order_doc,'blocks':reordered_blocks}
order_saved=req(staff,'PUT',order_target,{**changed_order_doc,'revision':order_initial['revision']})
assert order_saved['revision']==order_initial['revision']+1 and order_saved['has_draft_changes'] is True
assert all(order_saved[k]==v for k,v in changed_order_doc.items())
# A draft-only reorder may change update metadata and dirty/revision, but not
# the live order timestamp, schedule, identity or any non-block staff field.
save_mutable={'revision','has_draft_changes','blocks','updated_at'}
assert {k:v for k,v in order_saved.items() if k not in save_mutable}=={k:v for k,v in order_initial.items() if k not in save_mutable}
order_staff_readback(order_saved)
order_public_readback(old_public)

order_published=req(staff,'POST',order_target+'/publish',{'revision':order_saved['revision']})
assert order_published['revision']==order_saved['revision']+1 and order_published['status']=='published' and order_published['has_draft_changes'] is False
assert all(order_published[k]==v for k,v in changed_order_doc.items())
publish_mutable={'revision','has_draft_changes','updated_at','live_order_at'}
assert {k:v for k,v in order_published.items() if k not in publish_mutable}=={k:v for k,v in order_saved.items() if k not in publish_mutable}
order_staff_readback(order_published)
new_public={**old_public,'blocks':reordered_blocks}
order_public_readback(new_public)
assert block_keys(order_published['blocks'])==block_keys(old_public['blocks'])
print('PASS CNT-BLK-003 actual pure block reorder: repeated kinds/distinct values, exact revision save, staff detail/inventory, prior live detail/discovery unchanged until explicit publish, new exact order with same blocks and no other editorial changes.',flush=True)

# CNT-TAX-003: semantic kind and discovery taxonomy are independent fields.
# Reuse the earlier staff-approved synthetic tag, not a new taxonomy mutation.
semantic_kinds=('article','guide','landing')
tax_before=req(staff,'GET','/admin/content/taxonomy')
assert req(public,'GET','/content-taxonomy')==tax_before
assert tag in tax_before and set(semantic_kinds).isdisjoint(tax_before)
tax_key=uuid.uuid4().hex[:12]
tax_staff_before=req(staff,'GET','/admin/content')
tax_public_before=discovery_list()
def tax_document(kind,slug_suffix,tags):
 return {'slug':'kind-tax-'+tax_key+'-'+slug_suffix,'kind':kind,'title':'Synthetic semantic taxonomy '+slug_suffix,
  'summary':'Isolated current kind and approved discovery tag fixture.','tags':tags,
  'blocks':[{'kind':'paragraph','value':'Synthetic semantic body '+slug_suffix}],'seo_title':'','seo_description':''}
def tax_rejected(d,error):
 req(public,'GET','/content/'+d['slug'],expected=404)
 reject=req(staff,'POST','/admin/content',d,422)
 assert reject=={'error':error}
 assert req(staff,'GET','/admin/content')==tax_staff_before
 assert discovery_list()==tax_public_before
 assert req(staff,'GET','/admin/content/taxonomy')==tax_before and req(public,'GET','/content-taxonomy')==tax_before
 req(public,'GET','/content/'+d['slug'],expected=404)
# In both directions valid other fields cannot silently coerce a taxonomy
# label into a type or an unapproved type code into a discovery tag.
tax_rejected(tax_document(tag,'kind-is-tag',[tag]),'Loại, tiêu đề, slug hoặc giới thiệu không hợp lệ.')
for semantic in semantic_kinds:
 tax_rejected(tax_document(semantic,'tag-'+semantic,[semantic]),'Phân loại chưa được quản trị phê duyệt hoặc trùng lặp.')
published_tax=[]
for semantic in semantic_kinds:
 d=tax_document(semantic,semantic,[tag])
 row=req(staff,'POST','/admin/content',d)
 path='/admin/content/'+row['id'];public_path='/content/'+d['slug']
 assert row['status']=='draft' and row['has_draft_changes'] is True and all(row[k]==v for k,v in d.items())
 assert req(staff,'GET',path)==row
 assert [r for r in req(staff,'GET','/admin/content') if r['id']==row['id'] or r['slug']==d['slug']]==[row]
 req(public,'GET',public_path,expected=404)
 assert_discovery(row['id'],d['slug'])
 live=req(staff,'POST',path+'/publish',{'revision':row['revision']})
 assert live['id']==row['id'] and live['revision']==row['revision']+1 and live['status']=='published' and live['has_draft_changes'] is False
 assert all(live[k]==v for k,v in d.items())
 assert req(staff,'GET',path)==live
 assert [r for r in req(staff,'GET','/admin/content') if r['id']==live['id'] or r['slug']==d['slug']]==[live]
 expected={'id':live['id'],**d,'featured_rank':None}
 assert req(public,'GET',public_path)==expected
 assert [r for r in discovery_list() if r['id']==live['id'] or r['slug']==d['slug']]==[expected]
 published_tax.append((live,expected))
assert len({r['id'] for r,_ in published_tax})==len({r['slug'] for r,_ in published_tax})==3
assert [r['kind'] for r,_ in published_tax]==list(semantic_kinds) and all(r['tags']==[tag] for r,_ in published_tax)
staff_after=req(staff,'GET','/admin/content');public_after=discovery_list()
new_ids={r['id'] for r,_ in published_tax}
assert [r for r in staff_after if r['id'] not in new_ids]==tax_staff_before
assert [r for r in public_after if r['id'] not in new_ids]==tax_public_before
assert len(staff_after)==len(tax_staff_before)+3 and len(public_after)==len(tax_public_before)+3
for row,expected in published_tax:
 assert [r for r in staff_after if r['id']==row['id'] or r['slug']==row['slug']]==[row]
 assert [r for r in public_after if r['id']==row['id'] or r['slug']==row['slug']]==[expected]
 assert req(public,'GET','/content/'+row['slug'])==expected
assert req(staff,'GET','/admin/content/taxonomy')==tax_before and req(public,'GET','/content-taxonomy')==tax_before
print('PASS CNT-TAX-003 actual article/guide/landing each retain same approved discovery tag and distinct semantic kind through exact staff/public detail/discovery; reciprocal invalid kind/tag422 immutable authority; no taxonomy mutation.',flush=True)

# CNT-REL-002 / CNT-REL-003: a saved typed relation is a pointer, not
# copied prose. Exercise one isolated parent and two independently published
# children without changing the earlier related/lifecycle fixture.
relation_key=uuid.uuid4().hex[:12]
parent_marker='Synthetic parent own prose '+relation_key
child_marker_old='Synthetic child ORIGINAL independent body '+relation_key
child_marker_new='Synthetic child CHANGED independent body '+relation_key
sibling_marker='Synthetic surviving sibling independent body '+relation_key
assert len({parent_marker,child_marker_old,child_marker_new,sibling_marker})==4
def relation_document(label,blocks):
 return {'slug':'relation-'+relation_key+'-'+label,'kind':'article','title':'Synthetic linked '+label+' '+relation_key,
  'summary':'Independent synthetic relation fixture.','tags':[tag],
  'blocks':blocks,'seo_title':'','seo_description':''}
def relation_published(d):
 draft=req(staff,'POST','/admin/content',d)
 path='/admin/content/'+draft['id']
 assert draft['status']=='draft' and draft['has_draft_changes'] is True and all(draft[k]==v for k,v in d.items())
 assert req(staff,'GET',path)==draft
 req(public,'GET','/content/'+d['slug'],expected=404)
 assert_discovery(draft['id'],d['slug'])
 live=req(staff,'POST',path+'/publish',{'revision':draft['revision']})
 assert live['id']==draft['id'] and live['revision']==draft['revision']+1 and live['status']=='published'
 assert live['has_draft_changes'] is False and live['live_order_at'] is not None and all(live[k]==v for k,v in d.items())
 expected={'id':live['id'],**d,'featured_rank':None}
 assert req(staff,'GET',path)==live and req(public,'GET','/content/'+d['slug'])==expected
 assert [r for r in req(staff,'GET','/admin/content') if r['id']==live['id'] or r['slug']==d['slug']]==[live]
 assert [r for r in discovery_list() if r['id']==live['id'] or r['slug']==d['slug']]==[expected]
 return live,expected

relation_child_doc=relation_document('child',[{'kind':'paragraph','value':child_marker_old}])
relation_sibling_doc=relation_document('sibling',[{'kind':'paragraph','value':sibling_marker}])
child_initial,child_public_old=relation_published(relation_child_doc)
sibling_staff,sibling_public=relation_published(relation_sibling_doc)
relation_parent_doc=relation_document('parent',[{'kind':'paragraph','value':parent_marker},
 {'kind':'related','value':child_initial['id']},{'kind':'related','value':sibling_staff['id']}])
parent_staff,parent_public=relation_published(relation_parent_doc)
assert len({child_initial['id'],sibling_staff['id'],parent_staff['id']})==3
child_path='/admin/content/'+child_initial['id'];child_live_path='/content/'+relation_child_doc['slug']
relation_staff_baseline=req(staff,'GET','/admin/content')
relation_discovery_baseline=discovery_list()
def relation_authority(child_staff,child_public):
 # The collection's ordering may legitimately move this child on publication.
 # Exact parent/sibling/all other DTOs and relative order must not change.
 staff_rows=req(staff,'GET','/admin/content');live_rows=discovery_list()
 assert [r for r in staff_rows if r['id']!=child_initial['id']]==[r for r in relation_staff_baseline if r['id']!=child_initial['id']]
 assert [r for r in live_rows if r['id']!=child_initial['id']]==[r for r in relation_discovery_baseline if r['id']!=child_initial['id']]
 assert [r for r in staff_rows if r['id']==child_initial['id'] or r['slug']==relation_child_doc['slug']]==[child_staff]
 assert req(staff,'GET',child_path)==child_staff
 child_matches=[r for r in live_rows if r['id']==child_initial['id'] or r['slug']==relation_child_doc['slug']]
 if child_public is None:
  assert child_matches==[]
  req(public,'GET',child_live_path,expected=404)
 else:
  assert child_matches==[child_public] and req(public,'GET',child_live_path)==child_public
 for expected_staff,expected_live in ((parent_staff,parent_public),(sibling_staff,sibling_public)):
  actual_staff=req(staff,'GET','/admin/content/'+expected_staff['id'])
  actual_public=req(public,'GET','/content/'+expected_live['slug'])
  assert actual_staff==expected_staff and actual_public==expected_live
  assert [r for r in staff_rows if r['id']==expected_staff['id'] or r['slug']==expected_staff['slug']]==[expected_staff]
  assert [r for r in live_rows if r['id']==expected_live['id'] or r['slug']==expected_live['slug']]==[expected_live]
  if expected_staff['id']==parent_staff['id']:
   assert actual_staff['blocks']==actual_public['blocks']==relation_parent_doc['blocks']
   parent_projections=json.dumps([actual_staff,actual_public,*[r for r in live_rows if r['id']==parent_staff['id']]],ensure_ascii=False)
   assert parent_marker in parent_projections and all(m not in parent_projections for m in (child_marker_old,child_marker_new,sibling_marker))
relation_authority(child_initial,child_public_old)

# A child-only draft changes its private body but not either live document.
# Explicit child publication exposes only the new independent child narrative.
relation_child_updated={**relation_child_doc,'blocks':[{'kind':'paragraph','value':child_marker_new}]}
child_saved=req(staff,'PUT',child_path,{**relation_child_updated,'revision':child_initial['revision']})
assert child_saved['revision']==child_initial['revision']+1 and child_saved['status']=='published' and child_saved['has_draft_changes'] is True
assert all(child_saved[k]==v for k,v in relation_child_updated.items())
child_save_mutable={'revision','has_draft_changes','blocks','updated_at'}
assert {k:v for k,v in child_saved.items() if k not in child_save_mutable}=={k:v for k,v in child_initial.items() if k not in child_save_mutable}
relation_authority(child_saved,child_public_old)
child_published=req(staff,'POST',child_path+'/publish',{'revision':child_saved['revision']})
assert child_published['revision']==child_saved['revision']+1 and child_published['status']=='published' and child_published['has_draft_changes'] is False
assert all(child_published[k]==v for k,v in relation_child_updated.items())
child_publish_mutable={'revision','has_draft_changes','updated_at','live_order_at'}
assert {k:v for k,v in child_published.items() if k not in child_publish_mutable}=={k:v for k,v in child_saved.items() if k not in child_publish_mutable}
child_public_new={**child_public_old,'blocks':relation_child_updated['blocks']}
assert child_marker_new in json.dumps(child_public_new) and child_marker_old not in json.dumps(child_public_new)
relation_authority(child_published,child_public_new)
print('PASS CNT-REL-002 independent related body: actual parent typed target/control pointers and own prose stay exact through child-only draft/publish, no child body transclusion on staff/public/detail/discovery.',flush=True)

# Public eligibility is the live collection/detail intersection. Do not
# assume deleting the parent's persisted pointers or copying a child's body.
def relation_child_action(prev,action,status,expected_live):
 ack=req(staff,'POST',child_path+'/'+action,{'revision':prev['revision']})
 assert ack['id']==prev['id'] and ack['revision']==prev['revision']+1 and ack['status']==status
 assert all(ack[k]==v for k,v in relation_child_updated.items())
 assert ack['has_draft_changes'] is (status!='published')
 assert (ack['live_order_at'] is not None)==(status=='published')
 assert all(ack[k] is None for k in ('featured_rank','publish_at','unpublish_at','schedule_timezone','schedule_error'))
 transition_mutable={'revision','status','has_draft_changes','live_order_at','updated_at'}
 assert {k:v for k,v in ack.items() if k not in transition_mutable}=={k:v for k,v in prev.items() if k not in transition_mutable}
 relation_authority(ack,expected_live)
 return ack
child_unpublished=relation_child_action(child_published,'unpublish','unpublished',None)
child_republished=relation_child_action(child_unpublished,'publish','published',child_public_new)
child_archived=relation_child_action(child_republished,'archive','archived',None)
assert req(staff,'POST',child_path+'/publish',{'revision':child_archived['revision']},409)=={'error':'Nội dung đã lưu trữ.'}
relation_authority(child_archived,None)
print('PASS CNT-REL-003 actual related child public eligibility: exact current revision unpublish/republish/archive, target detail404/collection absence only nonlive, restored independent child DTO on republish, parent persisted pointers and surviving sibling exact; no terminal republish.',flush=True)

# CNT-PUB-LND-003: curation removal does not implicitly withdraw a
# historical published landing. Reuse the independent owned semantic
# landing from the earlier taxonomy proof; no campaign or new content.
landing_pairs=[(row,live) for row,live in published_tax if live['kind']=='landing']
assert len(landing_pairs)==1
landing_initial,landing_public_initial=landing_pairs[0]
landing_id=landing_initial['id'];landing_path='/admin/content/'+landing_id
landing_detail='/content/'+landing_public_initial['slug']
assert landing_initial['status']=='published' and landing_initial['has_draft_changes'] is False
assert landing_initial['featured_rank'] is None and landing_public_initial['featured_rank'] is None
assert landing_public_initial['kind']=='landing' and landing_public_initial['tags']==[tag]
assert landing_public_initial['blocks'] and landing_public_initial['blocks'][0]['kind']=='paragraph'
landing_staff_before=req(staff,'GET','/admin/content');landing_discovery_before=discovery_list()
assert req(staff,'GET',landing_path)==landing_initial and req(public,'GET',landing_detail)==landing_public_initial
assert [r for r in landing_staff_before if r['id']==landing_id or r['slug']==landing_public_initial['slug']]==[landing_initial]
assert [r for r in landing_discovery_before if r['id']==landing_id or r['slug']==landing_public_initial['slug']]==[landing_public_initial]
assert all(r['featured_rank']!=0 for r in landing_discovery_before)
def landing_feature(previous,rank):
 ack=req(staff,'PUT',landing_path+'/feature',{'revision':previous['revision'],'featured_rank':rank})
 assert ack['id']==landing_id and ack['revision']==previous['revision']+1 and ack['featured_rank']==rank
 assert ack['status']=='published' and ack['has_draft_changes'] is False and ack['live_order_at'] is not None
 mutable={'featured_rank','revision','live_order_at','updated_at'}
 assert {k:v for k,v in ack.items() if k not in mutable}=={k:v for k,v in previous.items() if k not in mutable}
 expected_live={**landing_public_initial,'featured_rank':rank}
 assert req(staff,'GET',landing_path)==ack and req(public,'GET',landing_detail)==expected_live
 staff_rows=req(staff,'GET','/admin/content');discovery_rows=discovery_list()
 assert [r for r in staff_rows if r['id']==landing_id or r['slug']==landing_public_initial['slug']]==[ack]
 assert [r for r in discovery_rows if r['id']==landing_id or r['slug']==landing_public_initial['slug']]==[expected_live]
 assert [r for r in staff_rows if r['id']!=landing_id]==[r for r in landing_staff_before if r['id']!=landing_id]
 assert [r for r in discovery_rows if r['id']!=landing_id]==[r for r in landing_discovery_before if r['id']!=landing_id]
 assert len(staff_rows)==len(landing_staff_before) and len(discovery_rows)==len(landing_discovery_before)
 if rank is not None:assert discovery_rows[0]==expected_live
 return ack
landing_featured=landing_feature(landing_initial,0)
landing_unfeatured=landing_feature(landing_featured,None)
assert landing_unfeatured['status']=='published' and landing_unfeatured['featured_rank'] is None
assert req(public,'GET',landing_detail)==landing_public_initial
assert req(staff,'GET','/admin/content/taxonomy')==tax_before and req(public,'GET','/content-taxonomy')==tax_before
print('PASS CNT-PUB-LND-003 actual published historical landing explicitly featured then removed from curation by exact revision; remains published with exact original public detail/discovery body/kind/tag/SEO, other records unchanged; no automatic withdrawal.',flush=True)

# CNT-BLK-001: actual constrained semantic block repertoire, not arbitrary
# layout or executable code. One isolated independent document, references
# current existing Catalog and separately published Content identities.
block_set_key=uuid.uuid4().hex[:12]
block_moc=req(public,'GET','/catalog/products/moc')
block_noma=req(public,'GET','/catalog/products/noma')
assert block_moc['model']['id']=='moc' and block_noma['model']['id']=='noma'
assert block_moc['model']['default_variant_id'] and block_noma['model']['default_variant_id']
block_category=block_moc['model']['category'];assert isinstance(block_category,str) and block_category.strip()
assert req(public,'GET','/content/'+sibling_public['slug'])==sibling_public
semantic_blocks=[
 {'kind':'heading','value':'Synthetic semantic heading '+block_set_key},
 {'kind':'paragraph','value':'Synthetic non-authoritative composition prose '+block_set_key},
 {'kind':'media','value':'/assets/storefront/21a9cbcb40e42432.webp','alt':'Synthetic authored illustrative media'},
 {'kind':'product','value':block_moc['model']['id']},
 {'kind':'products','value':block_moc['model']['id']+','+block_noma['model']['id']},
 {'kind':'category','value':block_category},
 {'kind':'related','value':sibling_public['id']},
 {'kind':'callout','value':'Synthetic semantic callout '+block_set_key},
 {'kind':'business','value':'Xem giải pháp doanh nghiệp'},
]
assert [b['kind'] for b in semantic_blocks]==['heading','paragraph','media','product','products','category','related','callout','business']
assert len({b['kind'] for b in semantic_blocks})==9
block_set_doc={'slug':'semantic-blocks-'+block_set_key,'kind':'article','title':'Synthetic constrained block repertoire',
 'summary':'Independent supported semantic block composition fixture.','tags':[tag],'seo_title':'','seo_description':'','blocks':semantic_blocks[:2]}
block_set_previous_staff=req(staff,'GET','/admin/content');block_set_previous_public=discovery_list()
block_set_created=req(staff,'POST','/admin/content',block_set_doc)
block_set_id=block_set_created['id'];block_set_path='/admin/content/'+block_set_id;block_set_detail='/content/'+block_set_doc['slug']
assert block_set_created['status']=='draft' and block_set_created['has_draft_changes'] is True and all(block_set_created[k]==v for k,v in block_set_doc.items())
def block_set_authority(ack,live=None):
 assert req(staff,'GET',block_set_path)==ack
 staff_rows=req(staff,'GET','/admin/content');public_rows=discovery_list()
 assert [r for r in staff_rows if r['id']==block_set_id or r['slug']==block_set_doc['slug']]==[ack]
 assert [r for r in staff_rows if r['id']!=block_set_id]==block_set_previous_staff
 assert [r for r in public_rows if r['id']!=block_set_id]==block_set_previous_public
 matches=[r for r in public_rows if r['id']==block_set_id or r['slug']==block_set_doc['slug']]
 if live is None:
  assert not matches
  req(public,'GET',block_set_detail,expected=404)
 else:
  assert matches==[live] and req(public,'GET',block_set_detail)==live
 assert req(public,'GET','/catalog/products/moc')==block_moc and req(public,'GET','/catalog/products/noma')==block_noma
 assert req(public,'GET','/content/'+sibling_public['slug'])==sibling_public
 assert req(staff,'GET','/admin/content/taxonomy')==tax_before and req(public,'GET','/content-taxonomy')==tax_before
block_set_authority(block_set_created)
# Exact ordered semantic payload through a separate actual draft save.
block_set_all={**block_set_doc,'blocks':semantic_blocks}
block_set_saved=req(staff,'PUT',block_set_path,{**block_set_all,'revision':block_set_created['revision']})
assert block_set_saved['id']==block_set_id and block_set_saved['revision']==block_set_created['revision']+1
assert block_set_saved['status']=='draft' and block_set_saved['has_draft_changes'] is True
assert all(block_set_saved[k]==v for k,v in block_set_all.items())
block_save_mutable={'revision','blocks','updated_at'}
assert {k:v for k,v in block_set_saved.items() if k not in block_save_mutable}=={k:v for k,v in block_set_created.items() if k not in block_save_mutable}
block_set_authority(block_set_saved)
# Invalid unknown semantic kind is not an extra presentation block. Use
# inert text, not executable markup, and the same valid current revision.
unsupported_blocks=[*semantic_blocks,{'kind':'html','value':'Synthetic unsupported kind only'}]
rejected_block=req(staff,'PUT',block_set_path,{**block_set_all,'blocks':unsupported_blocks,'revision':block_set_saved['revision']},422)
assert rejected_block=={'error':'Khối không hợp lệ.'}
block_set_authority(block_set_saved)
block_set_published=req(staff,'POST',block_set_path+'/publish',{'revision':block_set_saved['revision']})
assert block_set_published['id']==block_set_id and block_set_published['revision']==block_set_saved['revision']+1
assert block_set_published['status']=='published' and block_set_published['has_draft_changes'] is False
assert all(block_set_published[k]==v for k,v in block_set_all.items())
block_publish_mutable={'revision','status','has_draft_changes','updated_at','live_order_at'}
assert {k:v for k,v in block_set_published.items() if k not in block_publish_mutable}=={k:v for k,v in block_set_saved.items() if k not in block_publish_mutable}
block_set_live={'id':block_set_id,**block_set_all,'featured_rank':None}
block_set_authority(block_set_published,block_set_live)
print('PASS CNT-BLK-001 actual nine supported semantic block kinds exact ordered staff draft/save and public detail/discovery, canonical existing references, unsupported kind422 immutable authority; no arbitrary presentation execution or distinct combined block assertion.',flush=True)

# CNT-PUB-LND-001 / CNT-ADM-EDT-004: a separately owned semantic
# landing is its authored narrative and ordered typed references, not a
# special page template. The working document is edited through four
# distinct real revision-protected saves while the original live DTO stays.
landing_edit_key=uuid.uuid4().hex[:12]
landing_story='Synthetic authored landing story '+landing_edit_key
landing_story_revised='Synthetic revised landing story '+landing_edit_key
landing_edit_blocks=[
 {'kind':'heading','value':'Synthetic landing editorial heading '+landing_edit_key},
 {'kind':'paragraph','value':landing_story},
 {'kind':'media','value':'/assets/storefront/21a9cbcb40e42432.webp','alt':'Synthetic authored landing media'},
 {'kind':'products','value':block_moc['model']['id']+','+block_noma['model']['id']},
 {'kind':'category','value':block_category},
 {'kind':'related','value':sibling_public['id']},
]
assert [b['kind'] for b in landing_edit_blocks]==['heading','paragraph','media','products','category','related']
assert req(public,'GET','/catalog/products/moc')==block_moc and req(public,'GET','/catalog/products/noma')==block_noma
assert req(public,'GET','/content/'+sibling_public['slug'])==sibling_public
landing_edit_doc={'slug':'landing-composition-'+landing_edit_key,'kind':'landing',
 'title':'Synthetic editorial landing '+landing_edit_key,'summary':'Synthetic landing introduction '+landing_edit_key,
 'tags':[tag],'seo_title':'Synthetic landing SEO '+landing_edit_key,'seo_description':'Synthetic landing metadata',
 'blocks':landing_edit_blocks}
landing_edit_staff_before=req(staff,'GET','/admin/content')
landing_edit_live_before=discovery_list()
landing_edit_created=req(staff,'POST','/admin/content',landing_edit_doc)
landing_edit_id=landing_edit_created['id'];landing_edit_path='/admin/content/'+landing_edit_id
landing_edit_public_path='/content/'+landing_edit_doc['slug']
assert landing_edit_created['status']=='draft' and landing_edit_created['has_draft_changes'] is True
assert all(landing_edit_created[k]==v for k,v in landing_edit_doc.items())
def landing_edit_authority(expected_staff,expected_live):
 actual_staff=req(staff,'GET',landing_edit_path)
 staff_rows=req(staff,'GET','/admin/content');public_rows=discovery_list()
 assert actual_staff==expected_staff
 assert [r for r in staff_rows if r['id']==landing_edit_id or r['slug']==landing_edit_doc['slug']]==[expected_staff]
 assert [r for r in staff_rows if r['id']!=landing_edit_id]==landing_edit_staff_before
 assert [r for r in public_rows if r['id']!=landing_edit_id]==landing_edit_live_before
 matches=[r for r in public_rows if r['id']==landing_edit_id or r['slug']==landing_edit_doc['slug']]
 assert len(staff_rows)==len(landing_edit_staff_before)+1
 if expected_live is None:
  assert not matches and len(public_rows)==len(landing_edit_live_before)
  req(public,'GET',landing_edit_public_path,expected=404)
 else:
  assert matches==[expected_live] and len(public_rows)==len(landing_edit_live_before)+1
  assert req(public,'GET',landing_edit_public_path)==expected_live
 assert req(public,'GET','/catalog/products/moc')==block_moc and req(public,'GET','/catalog/products/noma')==block_noma
 assert req(public,'GET','/content/'+sibling_public['slug'])==sibling_public
 assert req(staff,'GET','/admin/content/taxonomy')==tax_before and req(public,'GET','/content-taxonomy')==tax_before
landing_edit_authority(landing_edit_created,None)
landing_edit_initial=req(staff,'POST',landing_edit_path+'/publish',{'revision':landing_edit_created['revision']})
assert landing_edit_initial['id']==landing_edit_id and landing_edit_initial['revision']==landing_edit_created['revision']+1
assert landing_edit_initial['status']=='published' and landing_edit_initial['has_draft_changes'] is False
assert all(landing_edit_initial[k]==v for k,v in landing_edit_doc.items())
landing_edit_original_live={'id':landing_edit_id,**landing_edit_doc,'featured_rank':None}
landing_edit_authority(landing_edit_initial,landing_edit_original_live)
print('PASS CNT-PUB-LND-001 actual independently published Landing title/summary and ordered authored heading/story/media/curated product-set/category/related references, exact staff/public detail/discovery and canonical current referenced identities; no rendered layout or price assertion.',flush=True)

# Exactly one operation per working-save revision. An add, one prose edit,
# a real nontrivial reorder, then removal of the same newly added callout.
def landing_edit_save(previous,expected_blocks):
 desired={**landing_edit_doc,'blocks':expected_blocks}
 ack=req(staff,'PUT',landing_edit_path,{**desired,'revision':previous['revision']})
 assert ack['id']==landing_edit_id and ack['revision']==previous['revision']+1
 assert ack['status']=='published' and ack['has_draft_changes'] is True
 assert all(ack[k]==v for k,v in desired.items())
 mutable={'revision','has_draft_changes','blocks','updated_at'}
 assert {k:v for k,v in ack.items() if k not in mutable}=={k:v for k,v in previous.items() if k not in mutable}
 landing_edit_authority(ack,landing_edit_original_live)
 return ack
added_callout={'kind':'callout','value':'Synthetic temporary called-out narrative '+landing_edit_key}
added_blocks=[*landing_edit_blocks,added_callout]
assert added_blocks[:-1]==landing_edit_initial['blocks'] and added_callout not in landing_edit_initial['blocks']
landing_added=landing_edit_save(landing_edit_initial,added_blocks)
edited_blocks=[{**b,'value':landing_story_revised} if i==1 else b for i,b in enumerate(added_blocks)]
assert [i for i,(a,b) in enumerate(zip(added_blocks,edited_blocks)) if a!=b]==[1]
assert edited_blocks[1]=={'kind':'paragraph','value':landing_story_revised}
landing_edited=landing_edit_save(landing_added,edited_blocks)
permutation=[1,0,2,4,3,6,5]
assert sorted(permutation)==list(range(len(edited_blocks))) and permutation!=list(range(len(edited_blocks)))
reordered_blocks=[edited_blocks[i] for i in permutation]
assert sorted(json.dumps(b,sort_keys=True) for b in reordered_blocks)==sorted(json.dumps(b,sort_keys=True) for b in edited_blocks)
assert reordered_blocks!=edited_blocks
landing_reordered=landing_edit_save(landing_edited,reordered_blocks)
assert reordered_blocks.count(added_callout)==1
removed_blocks=[b for b in reordered_blocks if b!=added_callout]
assert len(removed_blocks)==len(reordered_blocks)-1 and removed_blocks!=landing_edit_blocks
assert removed_blocks==[edited_blocks[i] for i in permutation if i!=6]
landing_removed=landing_edit_save(landing_reordered,removed_blocks)
assert landing_removed['revision']==landing_edit_initial['revision']+4
landing_edit_final=req(staff,'POST',landing_edit_path+'/publish',{'revision':landing_removed['revision']})
assert landing_edit_final['id']==landing_edit_id and landing_edit_final['revision']==landing_removed['revision']+1
assert landing_edit_final['status']=='published' and landing_edit_final['has_draft_changes'] is False
assert all(landing_edit_final[k]==v for k,v in {**landing_edit_doc,'blocks':removed_blocks}.items())
publish_mutable={'revision','has_draft_changes','updated_at','live_order_at'}
assert {k:v for k,v in landing_edit_final.items() if k not in publish_mutable}=={k:v for k,v in landing_removed.items() if k not in publish_mutable}
landing_edit_authority(landing_edit_final,{**landing_edit_original_live,'blocks':removed_blocks})
print('PASS CNT-ADM-EDT-004 actual four separate ordered block add/edit/reorder/remove revision PUTs, exact intended working deltas with immutable old public detail/discovery and other authority, final explicit publication exact final blocks; constrained operation scope only.',flush=True)
