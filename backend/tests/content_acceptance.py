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
req(staff,'POST','/admin/content',{**doc,'slug':slug+'-bad-tag','tags':['not approved']},422)

req(public,'GET',detail,expected=404)
assert req(staff,'GET',target)['title']==doc['title']
req(staff,'POST','/admin/content',doc,409)
req(staff,'PUT',target+'/feature',{'revision':row['revision'],'featured_rank':1},422)
row=req(staff,'POST',target+'/publish',{'revision':row['revision']});assert req(public,'GET',detail)['title']==doc['title']
assert raw(public,'GET',media_url)[0]==png
row=req(staff,'PUT',target+'/feature',{'revision':row['revision'],'featured_rank':2});assert req(public,'GET',detail)['featured_rank']==2
related=req(staff,'POST','/admin/content',{**doc,'slug':slug+'-related','blocks':[{'kind':'related','value':row['id']}]})
related_target='/admin/content/'+related['id']
related=req(staff,'POST',related_target+'/publish',{'revision':related['revision']})
assert req(public,'GET','/content/'+related['slug'])['blocks'][0]['value']==row['id']
related=req(staff,'PUT',related_target,{**doc,'slug':related['slug'],'blocks':[{'kind':'related','value':related['id']}],'revision':related['revision']})
req(staff,'POST',related_target+'/publish',{'revision':related['revision']},422)

invalid={**doc,'title':'Nội dung đang sửa','blocks':[{'kind':'product','value':'gone'}]}
row=req(staff,'PUT',target,{**invalid,'revision':row['revision']});assert row['has_draft_changes']
assert req(public,'GET',detail)['title']==doc['title']
req(staff,'POST',target+'/publish',{'revision':row['revision']},422);assert req(public,'GET',detail)['title']==doc['title']
req(staff,'PUT',target,{**doc,'revision':row['revision']-1},409)
row=req(staff,'PUT',target,{**doc,'title':'Bản đã duyệt','revision':row['revision']})
row=req(staff,'POST',target+'/unpublish',{'revision':row['revision']});req(public,'GET',detail,expected=404);raw(public,'GET',media_url,expected=404)
when=lambda n:(datetime.now(timezone.utc)+timedelta(seconds=n)).isoformat()
req(staff,'PUT',target+'/schedule',{'revision':row['revision'],'publish_at':when(60),'unpublish_at':when(5)},422)
row=req(staff,'PUT',target+'/schedule',{'revision':row['revision'],'publish_at':when(30),'unpublish_at':None})
row=req(staff,'PUT',target+'/schedule',{'revision':row['revision'],'publish_at':None,'unpublish_at':None});assert not row['publish_at']
# Each schedule stores the document at scheduling, not a reference to future edits.
row=req(staff,'PUT',target+'/schedule',{'revision':row['revision'],'publish_at':when(2),'unpublish_at':None})
row=req(staff,'PUT',target,{**doc,'title':'Thay đổi chưa xuất bản','revision':row['revision']})
time.sleep(2.15)
assert req(public,'GET',detail)['title']=='Bản đã duyệt'
row=req(staff,'GET',target);assert row['has_draft_changes']
row=req(staff,'PUT',target+'/schedule',{'revision':row['revision'],'publish_at':None,'unpublish_at':when(2)})
time.sleep(2.15);req(public,'GET',detail,expected=404)
row=req(staff,'GET',target);assert row['status']=='unpublished'
row=req(staff,'POST',target+'/archive',{'revision':row['revision']});assert row['status']=='archived'
req(staff,'PUT',target,{**doc,'revision':row['revision']},409)
assert any(r['id']==row['id'] and r['status']=='archived' for r in req(staff,'GET','/admin/content'))
print('PASS: guarded Content CMS; private draft; controlled taxonomy; bounded media upload and live-only media access; revision, unique slug; published snapshot; valid/invalid product and related references; curation; scheduled revisions + cancellation; expired visibility; non-destructive archive')
