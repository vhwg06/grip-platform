"""Developer reproducer for preliminary G18 (live, disposable QA runtime only).
Uses actual browser clock (Asia/Bangkok) and real HTTP, not simulated time.
"""
import datetime as dt, json, os, re, struct, time, uuid, zlib
from pathlib import Path
from zoneinfo import ZoneInfo
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
zone=ZoneInfo('Asia/Bangkok')
web=os.environ['QA_WEB_URL'].rstrip('/')
assert urlsplit(web).hostname is not None
# Runtime launch owner supplies disposable fixture credentials and URL.
assert os.environ.get('GRIP_SCHEDULE_REPRO_CONFIRMED_DISPOSABLE')=='yes'
prefix='g18-'+uuid.uuid4().hex[:10]
out=Path(os.environ['GRIP_SCHEDULE_REPRO_REPORT'])
report={'reference':'release6 acf89a0fc854db565cd49e562d9ab06cfadf5f53','clock_zone':'Asia/Bangkok','cases':{},'samples':[]}
def dump():
 out.parent.mkdir(parents=True,exist_ok=True)
 out.write_text(json.dumps(report,ensure_ascii=False,indent=2))
def now():return dt.datetime.now(zone)
def iso(t):return t.astimezone(dt.timezone.utc).isoformat().replace('+00:00','Z')
def target(t):return t.strftime('%Y-%m-%dT%H:%M')
def public_row(resp,slugs):
 if resp.status!=200:return {'status':resp.status,'present':False}
 rows=resp.json()
 return {'status':resp.status,'present':sorted(x.get('slug') for x in rows if x.get('slug') in slugs),'count':len(rows),'date':resp.headers.get('date'),'cache-control':resp.headers.get('cache-control')}
def staff_row(resp):
 if resp.status!=200:return {'status_code':resp.status}
 b=resp.json();return {k:b.get(k) for k in ('id','slug','status','revision','publish_at','unpublish_at','schedule_error','has_draft_changes')}
def chunk(tag,b):return struct.pack('>I',len(b))+tag+b+struct.pack('>I',zlib.crc32(tag+b)&0xffffffff)
png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1,1,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b'\0\x66\x88\xaa'))+chunk(b'IEND',b'')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or os.environ.get('GRIP_CHROMIUM') or None,args=['--no-sandbox'])
 admin=b.new_context(viewport={'width':1440,'height':900},locale='vi-VN',timezone_id='Asia/Bangkok')
 anon=b.new_context(viewport={'width':390,'height':844},locale='vi-VN',timezone_id='Asia/Bangkok')
 p=admin.new_page();p.set_default_timeout(10000)
 persist=anon.new_page();fresh=anon.new_page();detail_page=anon.new_page();network={'persist':0,'fresh':0}
 def count(key,res):
  if res.request.method=='GET' and urlsplit(res.url).path.endswith('/api/v1/content'):network[key]+=1
 persist.on('response',lambda res:count('persist',res));fresh.on('response',lambda res:count('fresh',res))
 try:
  p.goto(web+'/#/admin/products')
  p.get_by_label('Email quản trị',exact=True).fill(os.environ['QA_STAFF_EMAIL'])
  p.get_by_label('Mật khẩu quản trị',exact=True).fill(os.environ['QA_STAFF_PASSWORD'])
  p.get_by_role('button',name='Đăng nhập',exact=True).click()
  expect(p.get_by_role('heading',name='Đăng nhập quản trị')).to_have_count(0)
  report['browser_clock']=p.evaluate("({iso:new Date().toISOString(),zone:Intl.DateTimeFormat().resolvedOptions().timeZone,offset:new Date().getTimezoneOffset()})")
  for key in ('publish-only','paired','canceled'):
   slug=prefix+'-'+key;title='G18 synthetic '+key+' '+prefix
   p.goto(web+'/#/admin/content/new')
   p.get_by_label('Tiêu đề',exact=True).fill(title)
   p.get_by_label('Slug (đường dẫn công khai)',exact=True).fill(slug)
   p.get_by_label('Giới thiệu',exact=True).fill('Bản nội dung thử nghiệm lịch xuất bản.')
   p.get_by_role('textbox',name='Nội dung',exact=True).first.fill('Kiểm tra thời điểm hiển thị và gỡ bài.')
   if key=='paired':
    p.get_by_role('combobox',name='Loại khối',exact=True).select_option(label='Tiêu đề mục')
    p.get_by_role('button',name='Thêm khối',exact=True).click()
    p.get_by_role('textbox',name='Nội dung',exact=True).last.fill('Không gian sống')
    p.get_by_role('combobox',name='Loại khối',exact=True).select_option(label='Hình ảnh')
    p.get_by_role('button',name='Thêm khối',exact=True).click()
    p.locator('input[type=file]').set_input_files({'name':'synthetic.png','mimeType':'image/png','buffer':png})
    expect(p.get_by_role('status').filter(has_text='Đã tải ảnh')).to_be_visible()
    p.get_by_label('Mô tả thay thế',exact=True).fill('Ảnh tổng hợp một điểm ảnh.')
   with p.expect_response(lambda r:r.request.method=='POST' and urlsplit(r.url).path.endswith('/api/v1/admin/content')) as res:
    p.get_by_role('button',name='Lưu bản nháp',exact=True).click()
   response=res.value;assert response.status==200,(key,response.status)
   row=response.json()
   expect(p.get_by_role('status').filter(has_text='Đã lưu bản nháp')).to_be_visible()
   report['cases'][key]={'id':row['id'],'slug':slug,'title':title,'saved':staff_row(response)}
   dump()
  publish=now().replace(second=0,microsecond=0)+dt.timedelta(minutes=2)
  unpublish=publish+dt.timedelta(minutes=1)
  report['window']={'start_local':publish.isoformat(),'end_local':unpublish.isoformat(),'start_utc':iso(publish),'end_utc':iso(unpublish)}
  for key,q in report['cases'].items():
   p.goto(web+'/#/admin/content/'+q['id'])
   expect(p.get_by_role('heading',name=q['title'],exact=True)).to_be_visible()
   if not p.get_by_label('Giờ xuất bản',exact=True).is_visible(): p.get_by_text('Lên lịch',exact=True).click()
   expect(p.get_by_text('Múi giờ: Asia/Bangkok',exact=True)).to_be_visible()
   p.get_by_label('Giờ xuất bản',exact=True).fill(target(publish))
   if key=='paired':p.get_by_label('Giờ gỡ',exact=True).fill(target(unpublish))
   with p.expect_response(lambda r:r.request.method=='PUT' and urlsplit(r.url).path.endswith('/schedule')) as res:
    p.get_by_role('button',name='Lưu lịch',exact=True).click()
   response=res.value
   q['schedule_request']=response.request.post_data_json
   q['schedule_response']=staff_row(response)
   assert response.status==200,(key,response.status)
   assert dt.datetime.fromisoformat(q['schedule_request']['publish_at'].replace('Z','+00:00'))==publish
   if key=='paired':assert dt.datetime.fromisoformat(q['schedule_request']['unpublish_at'].replace('Z','+00:00'))==unpublish
   if key=='canceled':
    p.get_by_role('button',name='Hủy lịch',exact=True).click()
    with p.expect_response(lambda r:r.request.method=='PUT' and urlsplit(r.url).path.endswith('/schedule')) as cancel:
     p.get_by_role('button',name='Xác nhận hủy lịch',exact=True).click()
    q['cancel_request']=cancel.value.request.post_data_json;q['cancel_response']=staff_row(cancel.value)
    assert cancel.value.status==200
   dump()
  persist.goto(web+'/#/content');fresh.goto(web+'/#/content')
  expect(fresh.get_by_role('heading',name='Ý tưởng và cẩm nang')).to_be_visible()
  slugs=[q['slug'] for q in report['cases'].values()]
  def visible(page):return {key:page.get_by_text(q['title'],exact=True).count()>0 for key,q in report['cases'].items()}
  def poll():
   sample={'at':now().isoformat(),'utc':iso(now()),'network_before':dict(network),'persistent_before':visible(persist)}
   l=anon.request.get(web+'/api/v1/content',headers={'Cache-Control':'no-cache'});sample['api_list']=public_row(l,slugs)
   sample['api_detail']={};sample['staff']={}
   for key,q in report['cases'].items():
    detail=anon.request.get(web+'/api/v1/content/'+q['slug'],headers={'Cache-Control':'no-cache'})
    sample['api_detail'][key]={'status':detail.status,'slug':detail.json().get('slug') if detail.status==200 else None}
    sample['staff'][key]=staff_row(admin.request.get(web+'/api/v1/admin/content/'+q['id']))
   # Mimic previous QA same-document goto, then compare with explicit full reload.
   persist.goto(web+'/#/content');persist.wait_for_timeout(250)
   sample['same_url_goto']=visible(persist)
   fresh.reload();expect(fresh.get_by_role('heading',name='Ý tưởng và cẩm nang')).to_be_visible()
   sample['fresh_reload']=visible(fresh)
   sample['network_after']=dict(network)
   report['samples'].append(sample);dump()
   print(json.dumps({'at':sample['at'],'api':sample['api_list']['present'],'staff':{k:x.get('status') for k,x in sample['staff'].items()},'persistent':sample['same_url_goto'],'fresh':sample['fresh_reload'],'getCounts':network},ensure_ascii=False),flush=True)
  poll()
  checked_detail=False
  while now()<unpublish+dt.timedelta(seconds=15):
   time.sleep(5);poll()
   latest=report['samples'][-1]
   if publish+dt.timedelta(seconds=2)<now()<unpublish-dt.timedelta(seconds=12) and not checked_detail:
    checked_detail=True
    for key,q in report['cases'].items():
     detail_page.goto(web+'/#/content/'+q['slug'])
     detail_page.wait_for_timeout(500)
     q['during_detail_ui']={'at':now().isoformat(),'title_visible':detail_page.get_by_role('heading',name=q['title'],exact=True).count()>0,'unavailable':detail_page.get_by_role('heading',name='Nội dung không khả dụng',exact=True).count()>0}
     if key=='paired':q['during_detail_ui']['image_visible']=detail_page.get_by_role('img',name='Ảnh tổng hợp một điểm ảnh.').count()>0
    dump()
  for key in ('paired','canceled'):
   q=report['cases'][key];detail_page.goto(web+'/#/content/'+q['slug']);detail_page.wait_for_timeout(500)
   q['after_detail_ui']={'title_visible':detail_page.get_by_role('heading',name=q['title'],exact=True).count()>0,'unavailable':detail_page.get_by_role('heading',name='Nội dung không khả dụng',exact=True).count()>0}
  q=report['cases']['publish-only']
  fresh.goto(web+'/#/content/'+q['slug']);fresh.wait_for_timeout(700)
  q['fresh_detail_ui']=fresh.get_by_role('heading',name=q['title'],exact=True).count()>0
  report['completed']=True
  report['evaluation']={'before_window':[],'during_window':[],'after_window':[]}
  for sample in report['samples']:
   when=dt.datetime.fromisoformat(sample['at'])
   bucket='before_window' if when<publish else 'during_window' if when<unpublish else 'after_window'
   report['evaluation'][bucket].append({'at':sample['at'],'actual_api_detail':{k:v['status'] for k,v in sample['api_detail'].items()},'listing':sample['api_list']['present'],'reload_ui':sample['fresh_reload'],'same_url_ui':sample['same_url_goto'],'admin':{k:v.get('status') for k,v in sample['staff'].items()}})
  dump()
 finally:b.close()
