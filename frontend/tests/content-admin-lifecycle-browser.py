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
  p.get_by_role('button',name='Lưu bản nháp',exact=True).click()
  expect(p.get_by_role('heading',name='Không thể lưu bản nháp',exact=True)).to_be_visible()
  expect(p.get_by_label('Tiêu đề',exact=True)).to_have_value(title+' local unsaved')
  p.get_by_role('button',name='Tải lại bản đã lưu',exact=True).click()
  expect(p.get_by_role('button',name='Giữ thay đổi',exact=True)).to_be_visible()
  p.get_by_role('button',name='Giữ thay đổi',exact=True).click()
  expect(p.get_by_label('Tiêu đề',exact=True)).to_have_value(title+' local unsaved')
  expect(p.locator('.operation-error[role=alert]')).to_contain_text('Nội dung đã thay đổi. Tải lại trước khi lưu.')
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
  p.locator('.editor-toolbar').get_by_role('button',name='Lên lịch',exact=True).click()
  future=datetime.datetime.now(ZoneInfo('Asia/Bangkok'))+datetime.timedelta(days=2)
  first=future.strftime('%Y-%m-%dT%H:%M');second=(future+datetime.timedelta(hours=2)).strftime('%Y-%m-%dT%H:%M')
  p.get_by_label('Giờ xuất bản',exact=True).fill(second);p.get_by_label('Giờ gỡ',exact=True).fill(first)
  p.get_by_role('button',name='Lưu lịch',exact=True).click()
  # The alert explains the rejected save; the field describes which time is invalid.
  expect(p.get_by_role('alert').filter(has_text='Hệ thống chưa lưu lịch này.')).to_be_visible()
  unpublish_time=p.locator('#schedule-unpublish-time')
  reason='Thời điểm gỡ phải sau thời điểm xuất bản.'
  expect(unpublish_time).to_have_attribute('aria-invalid','true')
  expect(unpublish_time).to_have_accessible_description(reason)
  expect(p.get_by_text(reason,exact=True)).to_be_visible()
  assert current()['publish_at'] is None and current()['unpublish_at'] is None
  p.get_by_label('Giờ xuất bản',exact=True).fill(first);unpublish_time.fill(second)
  p.get_by_role('button',name='Lưu lịch',exact=True).click();saved('Đã cập nhật lịch.')
  row=current()
  assert row['publish_at'] and row['unpublish_at'] and row['status']=='published'
  assert datetime.datetime.fromisoformat(row['publish_at'].replace('Z','+00:00')).astimezone(ZoneInfo('Asia/Bangkok')).strftime('%Y-%m-%dT%H:%M')==first
  expect(p.locator('.schedule-state')).to_contain_text('Asia/Bangkok')
  p.get_by_role('button',name='Hủy lịch',exact=True).click()
  p.get_by_role('button',name='Xác nhận hủy lịch',exact=True).click();saved('Đã hủy lịch.')
  row=current();assert row['publish_at'] is None and row['unpublish_at'] is None and public().status==200
  action('Ngừng xuất bản');saved('Đã cập nhật trạng thái xuất bản.')
  assert public().status==404 and current()['status']=='unpublished'
  action('Lưu trữ nội dung');saved('Đã cập nhật trạng thái xuất bản.')
  assert current()['status']=='archived' and public().status==404
  expect(p.get_by_role('button',name='Lưu bản nháp',exact=True)).to_be_disabled()
  expect(p.get_by_role('button',name='Xuất bản ngay',exact=True)).to_have_count(0)
  assert p.locator('main').count()==1 and p.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors,errors
  print('PASS',width,'actual pending, injected failure read-back, optimistic conflict, actual publish/refresh recovery, schedule order/timezone/cancel/archive',flush=True)
  ctx.close();anon.close()
 browser.close()
