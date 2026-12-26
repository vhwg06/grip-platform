"""Editorial SRS checks with synthetic documents against a fresh local test database only."""
from datetime import datetime,timezone,timedelta
import json,os,time,uuid,urllib.request,urllib.error,urllib.parse,http.cookiejar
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
staff=client();public=client()
req(public,'GET','/admin/content',expected=(401,403))
req(staff,'POST','/admin/session',{'token':os.environ['ADMIN_TOKEN']},(200,204))
slug='edition-'+uuid.uuid4().hex[:12]
doc={'title':'Bản thử nghiệm','slug':slug,'kind':'guide','summary':'Một quy trình được kiểm thử.','tags':['Phòng khách'],'blocks':[{'kind':'heading','value':'Bắt đầu'},{'kind':'product','value':'moc'}]}
row=req(staff,'POST','/admin/content',doc); target='/admin/content/'+row['id']; detail='/content/'+slug
assert row['status']=='draft'
req(public,'GET',detail,expected=404)
assert req(staff,'GET',target)['title']==doc['title']
req(staff,'POST','/admin/content',doc,409)
req(staff,'PUT',target+'/feature',{'revision':row['revision'],'featured_rank':1},422)
row=req(staff,'POST',target+'/publish',{'revision':row['revision']});assert req(public,'GET',detail)['title']==doc['title']
row=req(staff,'PUT',target+'/feature',{'revision':row['revision'],'featured_rank':2});assert req(public,'GET',detail)['featured_rank']==2
invalid={**doc,'title':'Nội dung đang sửa','blocks':[{'kind':'product','value':'gone'}]}
row=req(staff,'PUT',target,{**invalid,'revision':row['revision']});assert row['has_draft_changes']
assert req(public,'GET',detail)['title']==doc['title']
req(staff,'POST',target+'/publish',{'revision':row['revision']},422);assert req(public,'GET',detail)['title']==doc['title']
req(staff,'PUT',target,{**doc,'revision':row['revision']-1},409)
row=req(staff,'PUT',target,{**doc,'title':'Bản đã duyệt','revision':row['revision']})
row=req(staff,'POST',target+'/unpublish',{'revision':row['revision']});req(public,'GET',detail,expected=404)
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
print('PASS: guarded Content CMS; private draft; revision, unique slug; published snapshot; invalid reference; curation; scheduled revisions + cancellation; expired visibility; non-destructive archive')
