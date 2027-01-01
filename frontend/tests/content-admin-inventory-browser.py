"""Actual Content Admin inventory, curation and semantic create chooser in disposable local services."""
import os,uuid,datetime,json,hashlib,time
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
base=os.environ['GRIP_TEST_WEB'].rstrip('/')
assert urlsplit(base).hostname=='127.0.0.1'
key=uuid.uuid4().hex[:8]
visual_gaps=[]
evidence=os.environ.get('GRIP_CONTENT_EVIDENCE_DIR')
observations=[]
source_path='figma/03-module-content/admin-content-inventory-and-curation/State-Content-Admin-Content-inventory-Search-no-result-Mobile-390__864-4368.svg'
source_blob='dac83e9dfff5a92f557c0c9a514aa92d8ac6028a'
if evidence:
 Path(evidence).mkdir(parents=True,exist_ok=True)
 source=(Path(__file__).resolve().parents[2]/source_path).read_bytes()
 assert hashlib.sha1(f'blob {len(source)}\0'.encode()+source).hexdigest()==source_blob
 (Path(evidence)/'inventory-search-no-result-source-864-4368.svg').write_bytes(source)
def search_visual(panel,query,width,phase):
 # Actual relative source component, not full-screen pixel parity. Never
 # hide an absent element or relax a visual assertion to pass.
 geo=panel.evaluate(r"""root=>{
  const rect=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height,right:r.right,bottom:r.bottom}};
  const rgb=s=>{const a=s.match(/[\d.]+/g)?.map(Number);return a&&a.length>=3?a:null;};
  const luminance=a=>a.slice(0,3).map(x=>x/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4).reduce((sum,x,i)=>sum+x*[.2126,.7152,.0722][i],0);
  function effectiveBackground(e){for(let p=e;p;p=p.parentElement)if(Number(getComputedStyle(p).opacity)!==1)return null;for(let p=e;p;p=p.parentElement){const c=getComputedStyle(p);if(c.backgroundImage!=='none'||Number(c.opacity)!==1)return null;const a=rgb(c.backgroundColor);if(!a)return null;if(a[3]===undefined||a[3]===1)return a;if(a[3]!==0)return null;}return null;}
  function item(e){if(!e)return null;const c=getComputedStyle(e),fg=rgb(c.color),bg=effectiveBackground(e);let contrast=null;if(fg&&bg&&(fg[3]===undefined||fg[3]===1)){const a=luminance(fg),b=luminance(bg);contrast=(Math.max(a,b)+.05)/(Math.min(a,b)+.05);}
   return {text:e.textContent.trim(),rect:rect(e),fg:c.color,bg:c.backgroundColor,effectiveBg:bg,contrast,luminance:bg?luminance(bg):null,overflow:e.scrollWidth>e.clientWidth+1,clientWidth:e.clientWidth,scrollWidth:e.scrollWidth};}
  return {viewport:[innerWidth,innerHeight],dpr:devicePixelRatio,documentWidth:document.documentElement.scrollWidth,panel:item(root),heading:item(root.querySelector('h2')),query:item(root.querySelector('.inventory-search-query')),guidance:item(root.querySelector('.inventory-search-guidance')),clear:item(root.querySelector('button')),note:item(root.querySelector('.inventory-search-note'))};
 }""")
 missing=[k for k in ('heading','query','guidance','clear','note') if geo[k] is None]
 reasons=[]
 if missing:reasons.append('missing source hierarchy '+','.join(missing))
 if geo['query'] and geo['query']['text']!=f'Tìm kiếm: “{query}”':reasons.append('query echo not exact literal')
 if geo['guidance'] and geo['guidance']['text']!='Thử từ khóa khác hoặc xóa bộ lọc.':reasons.append('guidance text mismatch')
 if geo['note'] and geo['note']['text']!='Không tìm kiếm theo ID nội bộ.':reasons.append('source lookup note absent/mismatch')
 if geo['documentWidth']>width or geo['dpr']!=1 or geo['viewport'][0]!=width:reasons.append('responsive overflow or viewport/DPR mismatch')
 for k in ('heading','query','guidance','clear','note'):
  it=geo[k]
  if it and (it['contrast'] is None or it['contrast']<4.5):reasons.append(k+' contrast below 4.5 or not measurable')
  if it and (it['overflow'] or it['rect']['width']<=0 or it['rect']['height']<=0 or it['rect']['x']<geo['panel']['rect']['x']-1 or it['rect']['right']>geo['panel']['rect']['right']+1):reasons.append(k+' clipped or outside source panel')
 if not missing:
  ordered=[geo[k]['rect'] for k in ('heading','query','guidance','clear','note')]
  if any(a['bottom']>b['y']+1 for a,b in zip(ordered,ordered[1:])):reasons.append('source region order/spacing')
  if geo['guidance']['luminance'] is None or geo['panel']['luminance'] is None or geo['guidance']['luminance']>=geo['panel']['luminance'] or geo['guidance']['rect']['width']<geo['panel']['rect']['width']*.75 or geo['guidance']['rect']['height']<geo['clear']['rect']['height']*2:reasons.append('distinct inset guidance missing/too compressed')
 if geo['clear'] and (geo['clear']['rect']['height']<40 or geo['clear']['luminance'] is None or geo['panel']['luminance'] is None or geo['clear']['luminance']>=geo['panel']['luminance']):reasons.append('dark primary clear/touch target')
 if reasons:visual_gaps.append({'width':width,'phase':phase,'reasons':reasons})
 observation={'width':width,'phase':phase,'geometry':geo,'gaps':reasons}
 observations.append(observation)
 print('W16 864:4368 ACTUAL '+json.dumps(observation,ensure_ascii=False),flush=True)
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ['GRIP_CHROMIUM'],args=['--no-sandbox'])
 staff=browser.new_context()
 assert staff.request.post(base+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status in (200,204)
 # Initial inventory is a separate real empty state, not search no-result.
 empty_api=staff.request.get(base+'/api/v1/admin/content');assert empty_api.status==200 and empty_api.json()==[]
 empty_page=staff.new_page();empty_page.goto(base+'/#/admin/content')
 expect(empty_page.locator('.inventory-initial').get_by_role('heading',name='Chưa có nội dung nào',exact=True)).to_be_visible()
 expect(empty_page.locator('.inventory-search-query')).to_have_count(0);empty_page.close()
 def draft(name,kind):
  doc={'slug':'inv-'+name+'-'+key,'title':'Synthetic '+name+' '+key,'summary':'Local inventory verification','kind':kind,'tags':['Không gian nhỏ'],'blocks':[{'kind':'paragraph','value':'Synthetic content'}],'seo_title':'','seo_description':''}
  r=staff.request.post(base+'/api/v1/admin/content',data=doc);assert r.status==200,('draft',r.status)
  return r.json()
 def action(doc,name):
  r=staff.request.post(base+'/api/v1/admin/content/'+doc['id']+'/'+name,data={'revision':doc['revision']});assert r.status==200,(name,r.status);return r.json()
 posted=action(draft('published','article'),'publish')
 r=staff.request.put(base+'/api/v1/admin/content/'+posted['id']+'/feature',data={'revision':posted['revision'],'featured_rank':1});assert r.status==200
 posted=r.json();drafted=draft('draft','guide')
 future=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(days=1)).isoformat()
 r=staff.request.put(base+'/api/v1/admin/content/'+drafted['id']+'/schedule',data={'revision':drafted['revision'],'publish_at':future,'unpublish_at':None,'schedule_timezone':'Asia/Bangkok'});assert r.status==200;drafted=r.json()
 removed=action(action(draft('unpublished','landing'),'publish'),'unpublish')
 archived=action(draft('archived','article'),'archive')
 for width in (390,720,1440):
  ctx=browser.new_context(viewport={'width':width,'height':1000},device_scale_factor=1,timezone_id='Asia/Bangkok')
  assert ctx.request.post(base+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status in (200,204)
  p=ctx.new_page();p.set_default_timeout(10000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
  def goto_inventory():
   p.goto(base+'/#/admin/content')
   expect(p.get_by_role('heading',name='Nội dung',exact=True)).to_be_visible()
  goto_inventory()
  if width<=760:
   expect(p.locator('.inventory-cards')).to_be_visible();expect(p.locator('.desktop-table')).not_to_be_visible()
   cards=p.locator('.inventory-cards li')
   assert cards.count()==3
  else:
   expect(p.locator('.desktop-table')).to_be_visible();expect(p.locator('.inventory-cards')).not_to_be_visible()
   cards=p.locator('.desktop-table tbody tr')
   assert cards.count()==3
  expect(cards.filter(has_text=posted['title'])).to_contain_text('Đã xuất bản')
  expect(cards.filter(has_text=drafted['title'])).to_contain_text('Bản nháp')
  expect(cards.filter(has_text=drafted['title'])).to_contain_text('Asia/Bangkok')
  expect(cards.filter(has_text=removed['title'])).to_contain_text('Đã ngừng xuất bản')
  expect(cards.filter(has_text=archived['title'])).to_have_count(0)
  if width<=760:p.locator('.filter-disclosure summary').click()
  p.get_by_role('combobox',name='Trạng thái',exact=True).select_option('archived')
  expect(cards.filter(has_text=archived['title'])).to_be_visible()
  assert cards.count()==1
  # Filter-only no-match stays distinct from a human-readable query.
  status=p.get_by_role('combobox',name='Trạng thái',exact=True);kind=p.get_by_role('combobox',name='Loại',exact=True)
  search=p.get_by_role('searchbox',name='Tìm theo tiêu đề hoặc slug',exact=True)
  def canonical():
   r=ctx.request.get(base+'/api/v1/admin/content');assert r.status==200
   return sorted(r.json(),key=lambda x:x['id'])
  before=canonical();writes=[]
  def observe_write(req):
   if req.method not in ('GET','HEAD','OPTIONS') and urlsplit(req.url).path.startswith('/api/v1/'):writes.append((req.method,urlsplit(req.url).path))
  p.on('request',observe_write)
  kind.select_option('guide')
  panel=p.locator('.inventory-empty');expect(panel.get_by_role('heading',name='Không tìm thấy nội dung phù hợp.',exact=True)).to_be_visible()
  expect(search).to_have_value('');expect(panel.locator('.inventory-search-query')).to_have_count(0)
  expect(p.locator('.inventory-count')).to_have_text('0 nội dung')
  panel.get_by_role('button',name='Xóa bộ lọc',exact=True).focus();p.keyboard.press('Enter')
  expect(status).to_have_value('active');expect(kind).to_have_value('');expect(cards).to_have_count(3)
  # Exact reference query against a genuinely existing published record.
  status.select_option('published');expect(cards).to_have_count(1);expect(cards.filter(has_text=posted['title'])).to_be_visible()
  for term in (posted['title'],posted['slug']):
   search.fill(term);expect(cards).to_have_count(1);expect(cards.filter(has_text=posted['title'])).to_be_visible();expect(panel).to_have_count(0)
  if width==390:p.set_viewport_size({'width':390,'height':620})
  exact_query='đèn ngoài trời';search.fill(exact_query)
  expect(panel.get_by_role('heading',name='Không tìm thấy nội dung phù hợp.',exact=True)).to_be_visible()
  expect(p.locator('.inventory-count')).to_have_text('0 nội dung');expect(search).to_have_value(exact_query)
  p.mouse.move(0,0)
  if width==390:
   assert p.viewport_size=={'width':390,'height':620}
  if evidence:
   panel.screenshot(path=str(Path(evidence)/f'inventory-search-no-result-{width}.png'),animations='disabled')
  search_visual(panel,exact_query,width,'exact-query')
  clear=panel.get_by_role('button',name='Xóa bộ lọc',exact=True);expect(clear).to_be_visible();clear.focus();expect(clear).to_be_focused();p.keyboard.press('Enter')
  expect(search).to_have_value('');expect(status).to_have_value('active');expect(cards).to_have_count(3);expect(cards.filter(has_text=posted['title'])).to_be_visible()
  assert canonical()==before and not writes
  # Treat markup-looking search input as literal and wrap a long word.
  long_query='Đèn <em data-qa-search-injection>an toàn</em> '+('x'*240);search.fill(long_query)
  expect(panel.get_by_role('heading',name='Không tìm thấy nội dung phù hợp.',exact=True)).to_be_visible()
  expect(search).to_have_value(long_query);expect(panel.locator('[data-qa-search-injection]')).to_have_count(0);expect(p.locator('.inventory-count')).to_have_text('0 nội dung')
  search_visual(panel,long_query,width,'long-literal')
  clear.focus();p.keyboard.press('Enter');expect(search).to_have_value('');expect(status).to_have_value('active');expect(cards).to_have_count(3)
  search.fill('   ');expect(cards).to_have_count(3);expect(panel).to_have_count(0);search.fill('')
  assert canonical()==before and not writes;p.remove_listener('request',observe_write)
  if width==390:p.set_viewport_size({'width':390,'height':1000})
  print('PASS W16 exact/long search and distinct filter-only reset, canonical inventory unchanged, zero UI writes',width,flush=True)
  p.get_by_role('combobox',name='Trạng thái',exact=True).select_option('active')
  p.get_by_role('searchbox',name='Tìm theo tiêu đề hoặc slug',exact=True).fill('notfound-'+key)
  expect(p.get_by_role('heading',name='Không tìm thấy nội dung phù hợp.',exact=True)).to_be_visible()
  p.get_by_role('button',name='Xóa bộ lọc',exact=True).click()
  expect(cards).to_have_count(3)
  p.get_by_role('link',name='Nội dung nổi bật',exact=True).click()
  expect(p.get_by_role('heading',name='Nội dung nổi bật',exact=True)).to_be_visible()
  curation=p.locator('.curation-cards' if width<=760 else '.placement-table')
  expect(curation.get_by_role('link',name=posted['title'],exact=True)).to_be_visible()
  expect(curation.get_by_role('link',name=drafted['title'],exact=True)).to_have_count(0)
  rank=curation.get_by_role('spinbutton',name='Thứ tự '+posted['title'],exact=True)
  rank.fill(str(width//10));curation.get_by_role('button',name='Lưu vị trí',exact=True).click()
  expect(p.get_by_role('status').filter(has_text='Đã cập nhật vị trí nổi bật')).to_be_visible()
  live=ctx.request.get(base+'/api/v1/content/'+posted['slug']);assert live.status==200 and live.json()['featured_rank']==width//10
  goto_inventory();p.get_by_role('link',name='Tạo nội dung',exact=True).click();expect(p.get_by_role('heading',name='Chọn loại nội dung',exact=True)).to_be_visible()
  for label,kind in [('Bài viết ý tưởng','article'),('Hướng dẫn','guide'),('Trang biên tập','landing')]:
   p.get_by_role('link',name='Chọn '+label,exact=True).click()
   expect(p.get_by_role('combobox',name='Loại nội dung',exact=True)).to_have_value(kind)
   p.get_by_role('link',name='Kho nội dung').click();p.get_by_role('link',name='Tạo nội dung',exact=True).click()
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  assert p.locator('main').count()==1 and not errors,errors
  print('PASS',width,'inventory desktop/mobile, lifecycle/schedule truth, filters, published curation rank, type choices',flush=True)
  ctx.close()
 # CNT-PUB-008: one real due-time failure fixture, separate from the existing
 # inventory counts above. Staff setup uses only supported disposable API calls.
 guest=browser.new_context()
 def staff_json(method,path,data=None):
  r=staff.request.fetch(base+'/api/v1'+path,method=method,**({'data':data} if data is not None else {}))
  assert r.status==200,(method,path,r.status);return r.json()
 def guest_json(path):
  r=guest.request.get(base+'/api/v1'+path);assert r.status==200,(path,r.status);return r.json()
 active_category=next(r for r in staff_json('GET','/admin/references') if r['kind']=='category' and r['name']=='Ghế băng')
 assert active_category['active'] and {'key':'bench','label':'Ghế băng'} in guest_json('/content-categories')
 original=action(draft('schedule-original','article'),'publish')
 assert original['status']=='published' and not original['has_draft_changes']
 target='/admin/content/'+original['id'];public_path='/content/'+original['slug']
 old_public=guest_json(public_path)
 def discovery_row():
  rows=[r for r in guest_json('/content') if r['id']==original['id']]
  assert len(rows)==1
  return rows[0]
 old_discovery=discovery_row()
 assert old_public['title']==original['title'] and old_public['blocks']==original['blocks']
 working={k:original[k] for k in ('slug','title','summary','kind','tags','blocks','seo_title','seo_description')}
 working.update(title='Synthetic failed scheduled replacement '+key,summary='Synthetic replacement must remain private after scheduling fails',
  blocks=[{'kind':'heading','value':'Replacement heading'},{'kind':'category','value':'bench'}])
 edited=staff_json('PUT',target,{**working,'revision':original['revision']})
 assert edited['status']=='published' and edited['has_draft_changes'] and edited['title']==working['title'] and edited['blocks']==working['blocks']
 assert guest_json(public_path)==old_public and discovery_row()==old_discovery
 due=datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(seconds=8)
 queued=staff_json('PUT',target+'/schedule',{'revision':edited['revision'],'publish_at':due.isoformat(),'unpublish_at':None,'schedule_timezone':'Asia/Bangkok'})
 assert queued['status']=='published' and queued['has_draft_changes'] and queued['publish_at'] and not queued['schedule_error']
 error='Danh mục tham chiếu không còn khả dụng.'
 try:
  retired=staff_json('PUT','/admin/references/'+active_category['id'],{**active_category,'active':False})
  assert not retired['active'] and datetime.datetime.now(datetime.timezone.utc)<due,'test must invalidate an active reference before due time'
  assert {'key':'bench','label':'Ghế băng'} not in guest_json('/content-categories')
  deadline=time.monotonic()+20
  failed=staff_json('GET',target)
  while not failed['schedule_error'] and time.monotonic()<deadline:
   time.sleep(.25)
   failed=staff_json('GET',target)
  assert datetime.datetime.now(datetime.timezone.utc)>=due and failed['schedule_error']==error and failed['revision']==queued['revision']+1
  assert failed['status']=='published' and failed['has_draft_changes'] and failed['title']==working['title'] and failed['blocks']==working['blocks']
  assert failed['publish_at'] is None and failed['unpublish_at'] is None and failed['schedule_timezone'] is None
  assert failed['live_order_at']==original['live_order_at'] and failed['featured_rank']==original['featured_rank']
  assert guest_json(public_path)==old_public and discovery_row()==old_discovery
 finally:
  # Restore only this disposable fixture category even if a test assertion fails.
  current=next(r for r in staff_json('GET','/admin/references') if r['id']==active_category['id'])
  if not current['active']:
   restored=staff_json('PUT','/admin/references/'+current['id'],{**current,'active':True});assert restored['active']
 assert {'key':'bench','label':'Ghế băng'} in guest_json('/content-categories')
 assert staff_json('GET',target)==failed and guest_json(public_path)==old_public and discovery_row()==old_discovery
 inventory_before=sorted(staff_json('GET','/admin/content'),key=lambda r:r['id'])
 assert [r for r in inventory_before if r['id']==failed['id']]==[failed]
 # Verify the actual failed schedule state through fresh Admin browser sessions;
 # observer starts after session creation, not during the explicit fixture mutations.
 for width in (390,720,1440):
  ctx=browser.new_context(viewport={'width':width,'height':1000},device_scale_factor=1,timezone_id='Asia/Bangkok')
  assert ctx.request.post(base+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status in (200,204)
  p=ctx.new_page();p.set_default_timeout(10000);errors=[];writes=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  def observe_failed_state(req):
   path=urlsplit(req.url).path
   # Catalog promotion projection is a read-only POST, not a mutation.
   if path.startswith('/api/v1/') and req.method not in ('GET','HEAD','OPTIONS') and not (req.method=='POST' and path=='/api/v1/promotions/catalog-prices'):
    writes.append((req.method,path))
  p.on('request',observe_failed_state)
  p.goto(base+'/#/admin/content')
  expect(p.get_by_role('heading',name='Nội dung',exact=True)).to_be_visible()
  if width<=760:
   expect(p.locator('.inventory-cards')).to_be_visible()
   expect(p.locator('.desktop-table')).not_to_be_visible()
   cards=p.locator('.inventory-cards li')
   p.locator('.filter-disclosure summary').click()
  else:
   expect(p.locator('.desktop-table')).to_be_visible()
   expect(p.locator('.inventory-cards')).not_to_be_visible()
   cards=p.locator('.desktop-table tbody tr')
  expect(p.get_by_role('combobox',name='Trạng thái',exact=True)).to_have_value('active')
  schedule=p.get_by_role('combobox',name='Trạng thái lịch',exact=True)
  expect(schedule).to_have_value('')
  schedule.select_option('failed')
  expect(p.locator('.inventory-count')).to_have_text('1 nội dung')
  expect(cards).to_have_count(1)
  row=cards.filter(has=p.get_by_role('link',name=working['title'],exact=True))
  expect(row).to_have_count(1)
  expect(row.get_by_text('Đã xuất bản',exact=True)).to_be_visible()
  expect(row.get_by_text('Có bản nháp mới',exact=True)).to_be_visible()
  expect(row.locator('.schedule-failed')).to_have_text('Lỗi lịch · Mở để kiểm tra')
  expect(row.locator('.schedule-failed')).to_be_visible()
  schedule.select_option('pending')
  expect(cards).to_have_count(1)
  expect(cards.filter(has=p.get_by_role('link',name=drafted['title'],exact=True))).to_be_visible()
  expect(row).to_have_count(0)
  schedule.select_option('none')
  expect(cards).to_have_count(2)
  expect(cards.filter(has=p.get_by_role('link',name=posted['title'],exact=True))).to_be_visible()
  expect(cards.filter(has=p.get_by_role('link',name=removed['title'],exact=True))).to_be_visible()
  expect(row).to_have_count(0)
  schedule.select_option('failed');expect(row).to_be_visible()
  row.get_by_role('link',name='Mở '+working['title'],exact=True).click()
  expect(p).to_have_url(base+'/#/admin/content/'+failed['id'])
  publication=p.locator('.publication-card')
  expect(publication.get_by_role('alert').filter(has_text=error)).to_have_text(error)
  expect(publication.get_by_text('Đã xuất bản',exact=True)).to_be_visible()
  expect(publication.get_by_text('Bản đã lưu có thay đổi chưa xuất bản.',exact=True)).to_be_visible()
  expect(p.get_by_role('heading',name='Bản nháp sau khi xuất bản',exact=True)).to_be_visible()
  expect(p.locator('.version-card').first).to_contain_text(original['title'])
  expect(p.locator('.version-card').first).to_contain_text(original['summary'])
  expect(p.locator('.version-card').nth(1)).to_contain_text(working['title'])
  expect(p.locator('.version-card').nth(1)).to_contain_text(working['summary'])
  expect(p.get_by_label('Tiêu đề',exact=True)).to_have_value(working['title'])
  expect(publication.locator('.schedule-state')).to_have_count(0)
  if not publication.locator('#publication-schedule').evaluate('el=>el.open'):publication.locator('#schedule-summary').click()
  expect(publication.locator('#schedule-publish-time')).to_be_visible()
  expect(publication.locator('#schedule-publish-time')).to_have_value('')
  expect(publication.locator('#schedule-unpublish-time')).to_have_value('')
  expect(publication.get_by_role('button',name='Lưu lịch',exact=True)).to_be_disabled()
  expect(publication.get_by_role('alert').filter(has_text=error)).to_be_visible()
  assert staff_json('GET',target)==failed and sorted(staff_json('GET','/admin/content'),key=lambda r:r['id'])==inventory_before
  assert guest_json(public_path)==old_public and discovery_row()==old_discovery
  assert not writes and not errors,(writes,errors)
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  print('PASS CNT-PUB-008',width,'real due-time invalid-reference failure retained, exact failed/pending/none inventory filters and editor actionable alert, prior live and saved draft distinguished, no retry or browser mutations',flush=True)
  ctx.close()
 guest.close()
 browser.close()
if evidence:
 (Path(evidence)/'inventory-search-no-result-evidence.json').write_text(json.dumps({'source_node':'864:4368','source_path':source_path,'source_blob':source_blob,'source_viewport':[390,620],'route':'#/admin/content','fixture':'synthetic published/draft/unpublished/archived inventory; fixed no-match query đèn ngoài trời; fresh local services','comparison_scope':'inventory-search-empty component, not whole-page parity','actual_images':{str(width):f'inventory-search-no-result-{width}.png' for width in (390,720,1440)},'observations':observations},ensure_ascii=False,indent=2),encoding='utf-8')
assert not visual_gaps, 'W16 source-relative search-no-result gaps: '+json.dumps(visual_gaps,ensure_ascii=False)
print('PASS W16 864:4368 relative query hierarchy, dark clear, contrast, safe long literal and responsive controls',flush=True)
