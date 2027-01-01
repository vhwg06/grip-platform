"""Real local CMS mutation/guard and deliberate scoped browser transport faults.
Fault responses are explicit dev-only intercepts, state independently checked via actual API.
"""
import os,uuid,datetime
from zoneinfo import ZoneInfo
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
base=os.environ['GRIP_TEST_WEB'].rstrip('/')
assert urlsplit(base).hostname=='127.0.0.1'
key=uuid.uuid4().hex[:8]
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.environ['GRIP_CHROMIUM'],args=['--no-sandbox'])
 for width in (390,720,1440):
  ctx=browser.new_context(viewport={'width':width,'height':900},timezone_id='Asia/Bangkok')
  anon=browser.new_context()
  assert ctx.request.post(base+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status in (200,204)
  slug=f'cms-life-{key}-{width}';title=f'Local synthetic lifecycle {width}'
  doc={'slug':slug,'title':title,'summary':'Synthetic lifecycle only','kind':'article','tags':[],'blocks':[{'kind':'paragraph','value':'Local authored prose'}],'seo_title':'','seo_description':''}
  r=ctx.request.post(base+'/api/v1/admin/content',data=doc);assert r.status==200;created=r.json();id=created['id']
  p=ctx.new_page();p.set_default_timeout(15000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
  def current():
   r=ctx.request.get(base+'/api/v1/admin/content');assert r.status==200
   return next(x for x in r.json() if x['id']==id)
  def public():return anon.request.get(base+'/api/v1/content/'+slug)
  def saved(msg):expect(p.get_by_role('status').filter(has_text=msg)).to_be_visible()
  def action(name):
   p.get_by_role('button',name=name,exact=True).click()
   p.get_by_role('button',name='Xác nhận',exact=True).click()
  p.goto(base+'/#/admin/content/'+id)
  expect(p.get_by_role('heading',name='Biên tập bài viết ý tưởng')).to_be_visible()
  # Hold one actual save request to observe true pending UI, then let request run.
  endpoint='**/api/v1/admin/content/'+id;held=[]
  def hold(route):
   if route.request.method=='PUT':held.append(route)
   else:route.continue_()
  p.route(endpoint,hold);p.get_by_label('Tiêu đề',exact=True).fill(title+' pending')
  p.get_by_role('button',name='Lưu bản nháp',exact=True).click()
  saved('Đang lưu bản nháp');assert len(held)==1
  assert current()['title']==title
  held.pop().continue_();saved('Đã lưu bản nháp.');p.unroute(endpoint,hold)
  assert current()['title']==title+' pending'
  # Genuine browser-level failed fetch (no HTTP response). State unchanged
  # in this controlled interception; UI cannot infer the mutation result.
  def offline(route):
   if route.request.method in ['PUT','POST']:route.abort('internetdisconnected')
   else:route.continue_()
  def reject(route):
   if route.request.method in ['PUT','POST']:route.fulfill(status=503,json={'error':'Synthetic temporary server failure'})
   else:route.continue_()
  def expect_transport_copy():
   alert=p.locator('.operation-error[role=alert]')
   expect(alert).to_contain_text('Không nhận được phản hồi từ máy chủ. Kiểm tra kết nối mạng rồi thử lại.')
   expect(alert).to_contain_text('Chưa xác nhận được kết quả.')
   expect(alert).not_to_contain_text('Failed to fetch')
  p.route(endpoint,offline);p.get_by_label('Tiêu đề',exact=True).fill(title+' retained')
  p.get_by_role('button',name='Lưu bản nháp',exact=True).click()
  expect(p.get_by_role('heading',name='Không thể lưu bản nháp',exact=True)).to_be_visible()
  expect_transport_copy()
  expect(p.get_by_label('Tiêu đề',exact=True)).to_have_value(title+' retained')
  before_readback=current();assert before_readback['title']==title+' pending'
  p.unroute(endpoint,offline)
  # A failed draft PUT has its own read-only recovery, not publication recovery.
  p.get_by_role('status').get_by_role('button',name='Đọc lại kết quả lưu',exact=True).click()
  saved('Đã đọc lại bản đã lưu; chưa thấy revision mới. Yêu cầu chưa được gửi lại.')
  after_readback=current();assert after_readback['revision']==before_readback['revision'] and after_readback['title']==before_readback['title']
  expect(p.get_by_label('Tiêu đề',exact=True)).to_have_value(title+' retained')
  p.get_by_role('button',name='Lưu bản nháp',exact=True).click();saved('Đã lưu bản nháp.')
  assert current()['title']==title+' retained'
  # Actual optimistic revision conflict preserves local edits, explicit discard reload.
  external=current();update={k:external[k] for k in ['slug','title','summary','kind','tags','blocks','seo_title','seo_description','revision']}
  update['title']=title+' external saved'
  p.get_by_label('Tiêu đề',exact=True).fill(title+' local unsaved')
  rr=ctx.request.put(base+'/api/v1/admin/content/'+id,data=update);assert rr.status==200
  external_saved=rr.json()
  assert external_saved['revision']==external['revision']+1 and external_saved['title']==update['title']
  with p.expect_response(lambda r:r.request.method=='PUT' and urlsplit(r.url).path==f'/api/v1/admin/content/{id}') as stale:
   p.get_by_role('button',name='Lưu bản nháp',exact=True).click()
  assert stale.value.status==409 and stale.value.json()=={'error':'Nội dung đã thay đổi. Tải lại trước khi lưu.'}
  assert stale.value.request.post_data_json['revision']==external['revision']
  expect(p.get_by_role('heading',name='Không thể lưu bản nháp',exact=True)).to_be_visible()
  expect(p.get_by_label('Tiêu đề',exact=True)).to_have_value(title+' local unsaved')
  expect(p.get_by_role('button',name='Lưu bản nháp',exact=True)).to_be_disabled()
  assert current()==external_saved
  p.get_by_role('button',name='Tải lại bản đã lưu',exact=True).click()
  expect(p.get_by_role('button',name='Giữ thay đổi',exact=True)).to_be_visible()
  p.get_by_role('button',name='Giữ thay đổi',exact=True).click()
  expect(p.get_by_label('Tiêu đề',exact=True)).to_have_value(title+' local unsaved')
  expect(p.locator('.operation-error[role=alert]')).to_contain_text('Nội dung đã thay đổi. Tải lại trước khi lưu.')
  expect(p.get_by_role('button',name='Lưu bản nháp',exact=True)).to_be_disabled()
  assert current()==external_saved
  print('PASS true stale revision409',width,'actual external saved snapshot and local edits unchanged, Save locked before/after Keep; explicit reload still required',flush=True)
  p.get_by_role('button',name='Tải lại bản đã lưu',exact=True).click()
  p.get_by_role('button',name='Xác nhận tải lại',exact=True).click()
  expect(p.get_by_label('Tiêu đề',exact=True)).to_have_value(title+' external saved')
  # Failed publication transport: real public remains 404, write actions disabled
  # until an explicit readback of the actual stored state.
  ep=endpoint+'/publish';p.route(ep,offline);action('Xuất bản ngay')
  expect(p.get_by_role('heading',name='Không thể xuất bản',exact=True)).to_be_visible()
  expect_transport_copy()
  assert public().status==404 and current()['status']=='draft'
  expect(p.get_by_role('button',name='Xuất bản ngay',exact=True)).to_be_disabled()
  p.unroute(ep,offline)
  p.get_by_role('button',name='Đọc lại trạng thái',exact=True).click()
  saved('Đã đọc lại trạng thái hiện tại')
  # A distinct HTTP failure keeps the real status and diagnostic details.
  p.route(ep,reject);action('Xuất bản ngay')
  expect(p.locator('.operation-error[role=alert]')).to_contain_text('Máy chủ chưa trả về kết quả thành công (HTTP 503).')
  expect(p.locator('.operation-error[role=alert]')).to_contain_text('Synthetic temporary server failure')
  expect(p.locator('.operation-error[role=alert]')).to_contain_text('Chưa xác nhận được kết quả.')
  assert public().status==404 and current()['status']=='draft'
  expect(p.get_by_role('button',name='Xuất bản ngay',exact=True)).to_be_disabled()
  p.unroute(ep,reject)
  def reject_projection(route):
   if route.request.method=='GET':route.fulfill(status=503,json={'error':'Synthetic refresh failure'})
   else:route.continue_()
  projection='**/api/v1/content';p.route(projection,reject_projection)
  p.get_by_role('button',name='Đọc lại trạng thái',exact=True).click()
  saved('Đã đọc lại trạng thái hiện tại')
  expect(p.get_by_role('status').filter(has_text='Chưa đọc lại được trạng thái công khai')).to_be_visible()
  expect(p.get_by_role('status').filter(has_text='Thao tác đã được ghi nhận')).to_have_count(0)
  assert public().status==404
  p.unroute(projection,reject_projection)
  p.get_by_role('button',name='Đọc lại trạng thái công khai',exact=True).click();saved('Đã đọc lại trạng thái công khai.')
  # Publish actually succeeds; only subsequent browser public-list read fails.
  p.route(projection,reject_projection)
  action('Xuất bản ngay');saved('Đã cập nhật trạng thái xuất bản.')
  expect(p.get_by_role('status').filter(has_text='Thao tác đã được ghi nhận')).to_be_visible()
  assert public().status==200 and public().json()['title']==title+' external saved'
  assert current()['status']=='published'
  p.unroute(projection,reject_projection);p.get_by_role('button',name='Đọc lại trạng thái công khai',exact=True).click()
  saved('Đã đọc lại trạng thái công khai.')
  # Invalid local action order cannot mutate the actual stored schedule.
  schedule_writes=[]
  def schedule_write(request):
   if request.method!='GET' and urlsplit(request.url).path==f'/api/v1/admin/content/{id}/schedule':schedule_writes.append(request.post_data_json)
  p.on('request',schedule_write)
  schedule_button=p.locator('.editor-toolbar').get_by_role('button',name='Lên lịch',exact=True)
  publish_time=p.get_by_label('Giờ xuất bản',exact=True);unpublish_time=p.locator('#schedule-unpublish-time')
  save_schedule=p.get_by_role('button',name='Lưu lịch',exact=True)
  reason='Thời điểm gỡ phải sau thời điểm xuất bản.'
  dialog=p.get_by_role('dialog',name='Lịch hành động chưa hợp lệ',exact=True)
  future=datetime.datetime.now(ZoneInfo('Asia/Bangkok'))+datetime.timedelta(days=2)
  first=future.strftime('%Y-%m-%dT%H:%M');second=(future+datetime.timedelta(hours=2)).strftime('%Y-%m-%dT%H:%M')
  def invalid_order(saved_row,write_count):
   schedule_button.click();publish_time.fill(second);unpublish_time.fill(first)
   # Inline validation is still field-linked before submission.
   expect(unpublish_time).to_have_attribute('aria-invalid','true')
   expect(unpublish_time).to_have_accessible_description(reason)
   expect(p.locator('#schedule-unpublish-error')).to_have_text(reason)
   save_schedule.click()
   expect(dialog).to_be_visible();expect(dialog.get_by_role('heading',name='Lịch hành động chưa hợp lệ',exact=True)).to_be_focused()
   alert=dialog.get_by_role('alert');expect(alert.get_by_text(reason,exact=True)).to_be_visible();expect(alert.get_by_text('Hệ thống chưa lưu lịch này.',exact=True)).to_be_visible()
   expect(dialog.get_by_text('Cần chỉnh lịch',exact=True)).to_be_visible()
   expect(dialog.locator('time').nth(0)).to_have_attribute('datetime',second)
   expect(dialog.locator('time').nth(1)).to_have_attribute('datetime',first)
   expect(dialog.locator('time').nth(0)).to_contain_text('Asia/Bangkok');expect(dialog.locator('time').nth(1)).to_contain_text('Asia/Bangkok')
   assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
   box=dialog.bounding_box();assert box and box['x']>=0 and box['y']>=0 and box['x']+box['width']<=width+1 and box['y']+box['height']<=901,box
   assert current()==saved_row and len(schedule_writes)==write_count
  before_invalid=current();assert before_invalid['publish_at'] is None and before_invalid['unpublish_at'] is None
  invalid_order(before_invalid,0)
  # Native keyboard confirmation state has an explicit safe draft discard action.
  p.keyboard.press('Tab');expect(dialog.get_by_role('button',name='Chỉnh lịch',exact=True)).to_be_focused()
  p.keyboard.press('Tab');expect(dialog.get_by_role('button',name='Hủy',exact=True)).to_be_focused()
  p.keyboard.press('Enter');expect(dialog).to_have_count(0);expect(p.locator('#schedule-summary')).to_be_focused()
  assert current()==before_invalid and len(schedule_writes)==0
  invalid_order(before_invalid,0);p.keyboard.press('Escape');expect(dialog).to_have_count(0);expect(p.locator('#schedule-summary')).to_be_focused()
  assert current()==before_invalid and len(schedule_writes)==0
  invalid_order(before_invalid,0)
  p.keyboard.press('Tab');expect(dialog.get_by_role('button',name='Chỉnh lịch',exact=True)).to_be_focused();p.keyboard.press('Enter')
  expect(dialog).to_have_count(0);expect(unpublish_time).to_be_focused()
  expect(publish_time).to_have_value(second);expect(unpublish_time).to_have_value(first)
  expect(unpublish_time).to_have_attribute('aria-invalid','true');expect(unpublish_time).to_have_accessible_description(reason)
  expect(p.locator('#schedule-unpublish-error')).to_be_visible()
  assert current()==before_invalid and len(schedule_writes)==0
  publish_time.fill(first);unpublish_time.fill(second)
  save_schedule.click();saved('Đã cập nhật lịch.')
  row=current();assert len(schedule_writes)==1
  assert row['publish_at'] and row['unpublish_at'] and row['status']=='published'
  assert datetime.datetime.fromisoformat(row['publish_at'].replace('Z','+00:00')).astimezone(ZoneInfo('Asia/Bangkok')).strftime('%Y-%m-%dT%H:%M')==first
  expect(p.locator('.schedule-state')).to_contain_text('Asia/Bangkok')
  # A later invalid proposed change must not cancel an existing authoritative schedule.
  invalid_order(row,1);dialog.get_by_role('button',name='Hủy',exact=True).click();expect(dialog).to_have_count(0);expect(p.locator('#schedule-summary')).to_be_focused()
  assert current()==row and len(schedule_writes)==1
  schedule_button.click();expect(publish_time).to_have_value(first);expect(unpublish_time).to_have_value(second)
  p.get_by_role('button',name='Hủy lịch',exact=True).click()
  p.get_by_role('button',name='Xác nhận hủy lịch',exact=True).click();saved('Đã hủy lịch.')
  row=current();assert len(schedule_writes)==2 and row['publish_at'] is None and row['unpublish_at'] is None and public().status==200
  action('Ngừng xuất bản');saved('Đã cập nhật trạng thái xuất bản.')
  assert public().status==404 and current()['status']=='unpublished'
  action('Lưu trữ nội dung');saved('Đã cập nhật trạng thái xuất bản.')
  assert current()['status']=='archived' and public().status==404
  expect(p.get_by_role('button',name='Lưu bản nháp',exact=True)).to_be_disabled()
  expect(p.get_by_role('button',name='Xuất bản ngay',exact=True)).to_have_count(0)
  assert p.locator('main').count()==1 and p.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors,errors
  print('PASS',width,'actual pending, injected failure read-back, optimistic conflict, actual publish/refresh recovery, schedule order/modal/edit/Keep/timezone/cancel/archive',flush=True)
  ctx.close();anon.close()
 # CNT-CUR-003 / CNT-ADM-EDT-003: featured placement is independent of
 # saved working content and publication scheduling. A/B are synthetic
 # published articles; all setup/cleanup writes are explicit staff API.
 for width in (390,1440):
  ctx=browser.new_context(viewport={'width':width,'height':900},device_scale_factor=1,timezone_id='Asia/Bangkok')
  anon=browser.new_context(viewport={'width':width,'height':900},device_scale_factor=1)
  assert ctx.request.post(base+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status in (200,204)
  def staff_json(method,path,data=None):
   r=ctx.request.fetch(base+'/api/v1'+path,method=method,**({'data':data} if data is not None else {}))
   assert r.status==200,(method,path,r.status);return r.json()
  def guest_json(path):
   r=anon.request.get(base+'/api/v1'+path);assert r.status==200,(path,r.status);return r.json()
  def feature_path(row):return '/admin/content/'+row['id']
  def live_path(row):return '/content/'+row['slug']
  def read_staff(row):return staff_json('GET',feature_path(row))
  def create_curated(role):
   title=f'Synthetic curated {role} {key}-{width}';slug=f'curated-{role}-{key}-{width}'
   doc={'title':title,'slug':slug,'summary':'Synthetic local curated group','kind':'article','tags':[],
    'blocks':[{'kind':'paragraph','value':'Synthetic original '+role+' body '+key},
     {'kind':'paragraph','value':'Synthetic '+role+' independent second block '+key}],
    'seo_title':'','seo_description':''}
   draft=staff_json('POST','/admin/content',doc)
   live=staff_json('POST',feature_path(draft)+'/publish',{'revision':draft['revision']})
   assert live['status']=='published' and live['has_draft_changes'] is False and live['blocks']==doc['blocks']
   return live,doc
  def time_stamp(value):return datetime.datetime.fromisoformat(value.replace('Z','+00:00'))
  def assert_rank_change(before,after,rank):
   assert after['id']==before['id'] and after['revision']==before['revision']+1 and after['featured_rank']==rank
   changed={'featured_rank','revision','live_order_at','updated_at'}
   assert {k:v for k,v in after.items() if k not in changed}=={k:v for k,v in before.items() if k not in changed}
   assert time_stamp(after['live_order_at'])>=time_stamp(before['live_order_at'])
   assert time_stamp(after['updated_at'])>=time_stamp(before['updated_at'])
   assert after['status']=='published'
  def set_rank(before,rank):
   row=staff_json('PUT',feature_path(before)+'/feature',{'revision':before['revision'],'featured_rank':rank})
   assert_rank_change(before,row,rank)
   return row
  # Do not change unrelated existing Curations to force a lead.
  assert not any(r['featured_rank'] is not None for r in guest_json('/content'))
  a,a_doc=create_curated('a')
  b,b_doc=create_curated('b')
  a=set_rank(a,1);b=set_rank(b,2)
  old_a=guest_json(live_path(a));old_b=guest_json(live_path(b))
  assert old_a['featured_rank']==1 and old_b['featured_rank']==2
  assert old_a['title']==a_doc['title'] and old_b['title']==b_doc['title']
  b_path=feature_path(b)
  working_doc={**b_doc,'title':b_doc['title']+' saved working draft',
   'blocks':[{'kind':'paragraph','value':'Synthetic revised private B body '+key},b_doc['blocks'][1]]}
  b=staff_json('PUT',b_path,{**working_doc,'revision':b['revision']})
  assert b['has_draft_changes'] is True and b['status']=='published' and guest_json(live_path(b))==old_b
  stored_time=(datetime.datetime.now(ZoneInfo('Asia/Bangkok'))+datetime.timedelta(days=7)).replace(second=0,microsecond=0)
  stored_local=stored_time.strftime('%Y-%m-%dT%H:%M')
  staged_local=(stored_time+datetime.timedelta(days=1)).strftime('%Y-%m-%dT%H:%M')
  b=staff_json('PUT',b_path+'/schedule',{'revision':b['revision'],'publish_at':None,
   'unpublish_at':stored_time.isoformat(),'schedule_timezone':'Asia/Bangkok'})
  assert b['publish_at'] is None and time_stamp(b['unpublish_at'])==stored_time and b['schedule_timezone']=='Asia/Bangkok'
  assert b['has_draft_changes'] is True and read_staff(b)==b
  p=ctx.new_page();guest=anon.new_page();p.set_default_timeout(12000);guest.set_default_timeout(12000)
  errors=[];writes=[]
  for current_page in (p,guest):current_page.on('pageerror',lambda e:errors.append(str(e)))
  readonly={'/api/v1/promotions/catalog-prices','/api/v1/cart/eligibility'}
  def observe(req):
   path=urlsplit(req.url).path
   if path.startswith('/api/v1/') and req.method not in ('GET','HEAD','OPTIONS') and not (req.method=='POST' and path in readonly):
    writes.append((req.method,path,req.post_data_json))
  p.on('request',observe);guest.on('request',observe)
  def public_order(expected_rank,lead):
   a_live=guest_json(live_path(a));b_live=guest_json(live_path(b))
   assert a_live==old_a and b_live=={**old_b,'featured_rank':expected_rank}
   rows=guest_json('/content')
   ids=[r['id'] for r in rows]
   assert [r for r in rows if r['id']==a['id']]==[old_a]
   assert [r for r in rows if r['id']==b['id']]==[{**old_b,'featured_rank':expected_rank}]
   assert ids.index(lead['id'])<ids.index(b['id'] if lead['id']==a['id'] else a['id'])
   assert next(r for r in rows if r['featured_rank'] is not None)['id']==lead['id']
   def list_get(response):
    return response.request.method=='GET' and urlsplit(response.url).path=='/api/v1/content'
   with guest.expect_response(list_get) as response:
    if guest.url==base+'/#/content':guest.reload()
    else:guest.goto(base+'/#/content')
   assert response.value.status==200
   assert [r['id'] for r in response.value.json()]==ids
   expected_title=old_a['title'] if lead['id']==a['id'] else old_b['title']
   expect(guest.locator('.lead').get_by_role('heading',name=expected_title,exact=True)).to_be_visible()
   expect(guest.locator('.lead a')).to_have_attribute('href','#'+live_path(lead))
   expect(guest.get_by_text(working_doc['title'],exact=True)).to_have_count(0)
   assert read_staff(a)==a and read_staff(b)==b
  public_order(2,a);assert not writes
  p.goto(base+'/#'+b_path)
  title_field=p.get_by_label('Tiêu đề',exact=True)
  expect(title_field).to_have_value(working_doc['title'])
  expect(p.get_by_role('heading',name='Bản nháp sau khi xuất bản',exact=True)).to_be_visible()
  p.locator('details summary').filter(has_text='Vị trí nổi bật').click()
  rank=p.get_by_label('Thứ tự (0–10000)',exact=True)
  rank_save=p.get_by_role('button',name='Lưu vị trí',exact=True)
  expect(rank).to_have_value('2');expect(rank_save).to_be_enabled()
  next_doc={**working_doc,'title':working_doc['title']+' explicitly saved'}
  title_field.fill(next_doc['title'])
  expect(rank_save).to_be_disabled()
  assert not writes and read_staff(b)==b and guest_json(live_path(b))==old_b
  def matching(method,path):
   return lambda response:response.request.method==method and urlsplit(response.url).path=='/api/v1'+path
  with p.expect_response(matching('PUT',b_path)) as saved_response:
   p.get_by_role('button',name='Lưu bản nháp',exact=True).click()
  assert saved_response.value.status==200
  expect(p.get_by_role('status').filter(has_text='Đã lưu bản nháp.')).to_be_visible()
  saved=saved_response.value.json()
  assert saved['revision']==b['revision']+1 and saved['title']==next_doc['title'] and saved['has_draft_changes'] is True
  assert {k:v for k,v in saved.items() if k not in ('title','revision','updated_at')}=={k:v for k,v in b.items() if k not in ('title','revision','updated_at')}
  assert writes==[('PUT','/api/v1'+b_path,{**next_doc,'revision':b['revision']})]
  b=saved;assert read_staff(b)==b and guest_json(live_path(b))==old_b
  # Draft save intentionally resets editor staging; now stage a different
  # valid time and open block 2, without saving schedule or changing prose.
  if not rank.is_visible():p.locator('details summary').filter(has_text='Vị trí nổi bật').click()
  expect(rank_save).to_be_enabled()
  p.locator('.editor-toolbar').get_by_role('button',name='Lên lịch',exact=True).click()
  off=p.locator('#schedule-unpublish-time')
  expect(off).to_have_value(stored_local)
  off.fill(staged_local)
  p.get_by_role('button',name='Sửa khối 2',exact=True).click()
  active=p.locator('#content-block-1.active-block')
  expect(active.locator('textarea')).to_have_value(next_doc['blocks'][1]['value'])
  rank.fill('0');expect(rank_save).to_be_enabled()
  before_rank=b
  with p.expect_response(matching('PUT',b_path+'/feature')) as rank_response:rank_save.click()
  assert rank_response.value.status==200
  b=rank_response.value.json();assert_rank_change(before_rank,b,0)
  expect(p.get_by_role('status').filter(has_text='Đã cập nhật thứ tự nổi bật. Các thay đổi đang nhập vẫn được giữ.')).to_be_visible()
  expect(title_field).to_have_value(next_doc['title'])
  expect(active.locator('textarea')).to_be_visible()
  expect(active.locator('textarea')).to_have_value(next_doc['blocks'][1]['value'])
  expect(off).to_be_visible()
  expect(off).to_have_value(staged_local);expect(rank).to_have_value('0')
  expect(p.get_by_role('heading',name='Bản nháp sau khi xuất bản',exact=True)).to_be_visible()
  assert time_stamp(b['unpublish_at'])==stored_time and b['schedule_timezone']=='Asia/Bangkok'
  expected_writes=[('PUT','/api/v1'+b_path,{**next_doc,'revision':before_rank['revision']-1}),
   ('PUT','/api/v1'+b_path+'/feature',{'revision':before_rank['revision'],'featured_rank':0})]
  assert writes==expected_writes
  public_order(0,b)
  # Real curation view sorts both rows, and removing featured placement is
  # deliberately not an unpublish/schedule/draft operation.
  p.goto(base+'/#/admin/content/featured')
  expect(p.get_by_role('heading',name='Nội dung nổi bật',exact=True)).to_be_visible()
  select=p.get_by_label('Vị trí',exact=True);expect(select).to_have_value('featured')
  rows=p.locator('.curation-cards li' if width==390 else '.placement-table tbody tr')
  pair=rows.filter(has=p.get_by_role('link',name=a['title'],exact=True)).or_(rows.filter(has=p.get_by_role('link',name=b['title'],exact=True)))
  expect(pair).to_have_count(2)
  expect(pair.nth(0).get_by_role('link',name=b['title'],exact=True)).to_be_visible()
  expect(pair.nth(0).locator('.position-number')).to_have_text('0')
  expect(pair.nth(1).get_by_role('link',name=a['title'],exact=True)).to_be_visible()
  expect(pair.nth(1).locator('.position-number')).to_have_text('1')
  target=pair.nth(0).get_by_role('button',name='Bỏ nổi bật',exact=True)
  before_remove=b
  with p.expect_response(matching('PUT',b_path+'/feature')) as removed:target.click()
  assert removed.value.status==200
  b=removed.value.json();assert_rank_change(before_remove,b,None)
  expect(p.get_by_role('status').filter(has_text='Đã cập nhật vị trí nổi bật.')).to_be_visible()
  expect(rows.get_by_role('link',name=b['title'],exact=True)).to_have_count(0)
  expect(rows.get_by_role('link',name=a['title'],exact=True)).to_be_visible()
  select.select_option('available')
  available=rows.filter(has=p.get_by_role('link',name=b['title'],exact=True))
  expect(available).to_have_count(1);expect(available.get_by_role('link',name=b['title'],exact=True)).to_be_visible()
  expect(available.locator('.position-number')).to_have_text('—')
  expect(available.get_by_text('Đã xuất bản',exact=True)).to_be_visible()
  expected_writes.append(('PUT','/api/v1'+b_path+'/feature',{'revision':before_remove['revision'],'featured_rank':None}))
  public_order(None,a)
  assert writes==expected_writes and not errors,(width,errors)
  # Explicit fixture cleanup of A's rank, not a browser mutation.
  set_rank(a,None)
  print('PASS CNT-CUR-003/CNT-ADM-EDT-003',width,'actual editor draft guard, exact independent rank save with staged time/block and stored schedule preserved, public lead reorder and curation removal; live content unchanged, only explicit draft and rank writes',flush=True)
  ctx.close();anon.close()
 browser.close()
