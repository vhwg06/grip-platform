"""Run inside a fresh local DB/Redis/API acceptance harness. Starts Vite in live mode, tests against the real Rust API."""
import os,socket,subprocess,time,uuid,urllib.parse,urllib.request,struct,zlib
from playwright.sync_api import sync_playwright,expect
api=os.environ['GRIP_TEST_API']; u=urllib.parse.urlparse(api)
assert u.hostname in ('127.0.0.1','localhost'); slug='live-cms-'+uuid.uuid4().hex[:9]
server=None
base=os.environ.get('GRIP_TEST_WEB','').rstrip('/')
if base:
 assert urllib.parse.urlparse(base).hostname in ('127.0.0.1','localhost')
else:
 with socket.socket() as s:s.bind(('127.0.0.1',0)); port=s.getsockname()[1]
 base='http://127.0.0.1:'+str(port)
 env={**os.environ,'VITE_API_MODE':'live','VITE_API_BASE_URL':'/api/v1','GRIP_API_PROXY_TARGET':u.scheme+'://'+u.netloc}
 server=subprocess.Popen(['node','node_modules/vite/bin/vite.js','--host','127.0.0.1','--port',str(port),'--strictPort'],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT)
try:
 for _ in range(80):
  try:
   if urllib.request.urlopen(base,timeout=.25).status==200:break
  except Exception:time.sleep(.15)
 else:raise AssertionError('Vite did not start')
 with sync_playwright() as p:
  b=p.chromium.launch(executable_path=os.getenv('GRIP_CHROMIUM') or None,args=['--no-sandbox'])
  staff=b.new_context(viewport={'width':1440,'height':880});visitor=b.new_context(viewport={'width':390,'height':844})
  page=staff.new_page(); other=visitor.new_page(); errors=[];page.on('pageerror',lambda e:errors.append(str(e)));other.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(base+'/#/admin/content');expect(page.get_by_role('link',name='Đăng nhập quản trị')).to_be_visible()
  assert staff.request.post(base+'/api/v1/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status in (200,204)
  page.get_by_role('button',name='Kiểm tra lại').click()
  page.get_by_text('Quản lý phân loại',exact=True).click()
  newtag='Chủ đề thử '+uuid.uuid4().hex[:6]
  page.get_by_label('Tên phân loại mới').fill(newtag)
  page.get_by_role('button',name='Thêm phân loại').click()
  expect(page.get_by_role('status').filter(has_text='Đã tạo phân loại')).to_be_visible()
  page.get_by_role('link',name='Tạo nội dung',exact=True).click()
  page.get_by_role('link',name='Chọn Bài viết ý tưởng',exact=True).click()
  page.get_by_role('checkbox',name=newtag,exact=True).check()
  page.get_by_label('Tiêu đề',exact=True).fill('Bài viết thử thực tế');page.get_by_label('Slug (đường dẫn công khai)').fill(slug)
  page.get_by_label('Giới thiệu',exact=True).fill('Mẫu kiểm thử tích hợp cục bộ.');page.locator('.block textarea').fill('Bản ghi kiểm thử tổng hợp.')
  # Synthetic 1x1 RGB PNG made just for this test.
  def chunk(t,x):return struct.pack('>I',len(x))+t+x+struct.pack('>I',zlib.crc32(t+x)&0xffffffff)
  png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1,1,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b'\0\x66\x88\xaa'))+chunk(b'IEND',b'')
  page.get_by_label('Loại khối').select_option('media');page.get_by_role('button',name='Thêm khối').click()
  page.locator('input[type=file]').set_input_files({'name':'synthetic.png','mimeType':'image/png','buffer':png})
  expect(page.get_by_role('status').filter(has_text='Đã tải ảnh')).to_be_visible()
  page.get_by_label('Mô tả thay thế').fill('Hình tổng hợp kiểm thử')
  page.get_by_role('button',name='Lưu bản nháp',exact=True).click()
  expect(page.get_by_role('status').filter(has_text='Đã lưu bản nháp')).to_be_visible()
  page.get_by_role('link',name='Xem trước bản đã lưu').click()
  page.wait_for_function("Array.from(document.images).some(i=>i.alt==='Hình tổng hợp kiểm thử'&&i.complete&&i.naturalWidth===1)")
  page.get_by_role('link',name='Quay lại bản nháp').click()
  other.goto(base+'/#/content/'+slug);expect(other.get_by_role('heading',name='Nội dung không khả dụng')).to_be_visible()
  page.get_by_role('button',name='Xuất bản ngay').click();page.get_by_role('button',name='Xác nhận',exact=True).click()
  expect(page.get_by_role('status').filter(has_text='Đã cập nhật trạng thái')).to_be_visible()
  other.reload();expect(other.get_by_role('heading',name='Bài viết thử thực tế',exact=True)).to_be_visible()
  expect(other.locator('.content-reading .tags').get_by_role('link',name=newtag,exact=True)).to_be_visible()
  image=other.get_by_role('img',name='Hình tổng hợp kiểm thử')
  expect(image).to_be_visible()
  other.wait_for_function("Array.from(document.images).some(i=>i.alt==='Hình tổng hợp kiểm thử'&&i.complete&&i.naturalWidth===1)")
  media_url=image.get_attribute('src')
  editor=page.url
  page.get_by_role('link',name='Kho nội dung').click()
  page.get_by_role('link',name='Nội dung nổi bật',exact=True).click()
  expect(page.get_by_role('heading',name='Nội dung nổi bật',exact=True)).to_be_visible()
  page.get_by_label('Vị trí',exact=True).select_option('available')
  rank=page.locator('.desktop-table').get_by_role('spinbutton',name='Thứ tự Bài viết thử thực tế',exact=True);rank.fill('1')
  page.get_by_role('button',name='Lưu vị trí',exact=True).click()
  expect(page.get_by_role('status').filter(has_text='Đã cập nhật vị trí nổi bật.')).to_be_visible()
  page.get_by_label('Vị trí',exact=True).select_option('featured')
  expect(page.get_by_role('link',name='Bài viết thử thực tế',exact=True)).to_be_visible()
  other.goto(base+'/#/content');expect(other.locator('.lead').get_by_role('heading',name='Bài viết thử thực tế')).to_be_visible()
  page.goto(editor)


  page.get_by_role('button',name='Lưu trữ nội dung').click();page.get_by_role('button',name='Xác nhận',exact=True).click()
  expect(page.get_by_role('status').filter(has_text='Đã cập nhật trạng thái')).to_be_visible()
  other.goto(base+'/#/content/'+slug);expect(other.get_by_role('heading',name='Nội dung không khả dụng')).to_be_visible()
  assert visitor.request.get(base+media_url).status==404
  # CNT-ADM-PRV-002 / CNT-SEC-003: a known saved-preview ID is not
  # authorization. Keep an isolated old live article and a distinct dirty
  # draft/private media; all setup and denied API attempts are explicit.
  secure_key=uuid.uuid4().hex[:8]
  secure_slug='private-preview-'+secure_key
  old_title='Synthetic live preview security '+secure_key
  old_body='Synthetic public original '+secure_key
  draft_title='Synthetic private draft '+secure_key
  draft_body='Synthetic private body '+secure_key
  private_alt='Synthetic private image '+secure_key
  old_doc={'slug':secure_slug,'title':old_title,'summary':'Synthetic local preview authority',
   'kind':'article','tags':[],'blocks':[{'kind':'paragraph','value':old_body}],
   'seo_title':'','seo_description':''}
  api_path=base+'/api/v1'
  def staff_json(method,path,data=None):
   r=staff.request.fetch(api_path+path,method=method,**({'data':data} if data is not None else {}))
   assert r.status==200,(method,path,r.status)
   return r.json()
  secure=staff_json('POST','/admin/content',old_doc)
  secure_id=secure['id'];staff_path='/admin/content/'+secure_id;public_path='/content/'+secure_slug
  secure=staff_json('POST',staff_path+'/publish',{'revision':secure['revision']})
  assert secure['status']=='published' and secure['has_draft_changes'] is False
  live=visitor.request.get(api_path+public_path);assert live.status==200
  live_snapshot=live.json()
  assert live_snapshot['id']==secure_id and live_snapshot['title']==old_title and live_snapshot['blocks']==old_doc['blocks']
  media=staff.request.post(api_path+'/admin/editorial-media',data=png,headers={'Content-Type':'image/png'})
  assert media.status==200
  private_ref=media.json()['value'];assert private_ref.startswith('media:')
  media_id=private_ref.split(':',1)[1];assert str(uuid.UUID(media_id))==media_id
  private_media='/admin/editorial-media/'+media_id;public_media='/content-media/'+media_id
  draft_doc={**old_doc,'title':draft_title,'summary':'Synthetic unpublished change',
   'blocks':[{'kind':'paragraph','value':draft_body},{'kind':'media','value':private_ref,'alt':private_alt}]}
  working=staff_json('PUT',staff_path,{**draft_doc,'revision':secure['revision']})
  assert working['status']=='published' and working['has_draft_changes'] is True
  assert working['revision']==secure['revision']+1 and working['title']==draft_title and working['blocks']==draft_doc['blocks']
  def reconcile():
   assert staff_json('GET',staff_path)==working
   current=visitor.request.get(api_path+public_path);assert current.status==200 and current.json()==live_snapshot
   discovery=visitor.request.get(api_path+'/content');assert discovery.status==200
   assert [row for row in discovery.json() if row['id']==secure_id or row['slug']==secure_slug]==[live_snapshot]
   private=staff.request.get(api_path+private_media);assert private.status==200 and private.body()==png
   assert private.headers.get('content-type')=='image/png'
   assert visitor.request.get(api_path+public_media).status==404
  reconcile()
  preview_url=base+'/#'+staff_path+'/preview'
  readonly_posts={'/api/v1/cart/eligibility','/api/v1/promotions/catalog-prices'}
  def observe_preview(page):
   errors=[];writes=[];media_reads=[]
   page.on('pageerror',lambda e:errors.append(str(e)))
   def observe(req):
    path=urllib.parse.urlsplit(req.url).path
    if path==('/api/v1'+private_media):media_reads.append(req.method)
    if path.startswith('/api/v1/') and req.method not in ('GET','HEAD','OPTIONS') and not (req.method=='POST' and path in readonly_posts):
     writes.append((req.method,path))
   page.on('request',observe)
   return errors,writes,media_reads
  def inventory_get(res):
   return res.request.method=='GET' and urllib.parse.urlsplit(res.url).path=='/api/v1/admin/content'
  def visit_preview(page,action,status):
   with page.expect_response(inventory_get) as inventory:action()
   assert inventory.value.status==status
  def allowed_preview(page):
   expect(page.get_by_text('Bản xem trước riêng tư',exact=False).first).to_be_visible()
   expect(page.get_by_role('heading',name=draft_title,exact=True)).to_be_visible()
   expect(page.get_by_text(draft_body,exact=True)).to_be_visible()
   expect(page.get_by_text(old_body,exact=True)).to_have_count(0)
   image=page.get_by_role('img',name=private_alt,exact=True)
   expect(image).to_be_visible()
   expect(image).to_have_attribute('src','/api/v1'+private_media)
   image.scroll_into_view_if_needed()
   page.wait_for_function('(alt)=>Array.from(document.images).some(i=>i.alt===alt&&i.complete&&i.naturalWidth===1)',arg=private_alt)
  def denied_preview(page):
   expect(page.get_by_role('heading',name='Quản trị nội dung',exact=True)).to_be_visible()
   expect(page.get_by_role('alert')).to_be_visible()
   expect(page.get_by_role('link',name='Đăng nhập quản trị',exact=True)).to_be_visible()
   expect(page.locator('.content-reading')).to_have_count(0)
   expect(page.get_by_text(draft_title,exact=True)).to_have_count(0)
   expect(page.get_by_text(draft_body,exact=True)).to_have_count(0)
   expect(page.get_by_role('img',name=private_alt,exact=True)).to_have_count(0)
   expect(page.locator('img[src="/api/v1'+private_media+'"]')).to_have_count(0)
  def public_original(page):
   page.goto(base+'/#'+public_path)
   expect(page.get_by_role('heading',name=old_title,exact=True)).to_be_visible()
   expect(page.get_by_text(old_body,exact=True)).to_be_visible()
   expect(page.get_by_text(draft_title,exact=True)).to_have_count(0)
   expect(page.get_by_text(draft_body,exact=True)).to_have_count(0)
   expect(page.get_by_role('img',name=private_alt,exact=True)).to_have_count(0)
  def deny_direct(ctx,status,attempt_mutation=True):
   def deny(method,path,data=None):
    response=ctx.request.fetch(api_path+path,method=method,**({'data':data} if data is not None else {}))
    assert response.status==status,(method,path,response.status)
    # Denial responses cannot carry the private snapshot or image bytes.
    body=response.body()
    assert all(token.encode() not in body for token in (draft_title,draft_body,private_alt,private_ref))
    assert body!=png
   deny('GET',staff_path);deny('GET',private_media)
   assert ctx.request.get(api_path+public_media).status==404
   if attempt_mutation:
    denied_doc={**draft_doc,'title':'Synthetic unauthorized edit '+secure_key,'revision':working['revision']}
    deny('PUT',staff_path,denied_doc)
    reconcile()
    deny('GET',staff_path);deny('GET',private_media)
    deny('POST',staff_path+'/publish',{'revision':working['revision']})
    reconcile()
    deny('GET',staff_path);deny('GET',private_media)
  # Guest and genuinely authenticated support are tested in separate fresh
  # contexts at both widths, against exact known IDs and correct revisions.
  for width in (390,1440):
   for role,status in (('guest',401),('support',403)):
    role_ctx=b.new_context(viewport={'width':width,'height':900},device_scale_factor=1)
    try:
     if role=='support':
      assert role_ctx.request.post(api_path+'/admin/session',data={'token':os.environ['ADMIN_SUPPORT_TOKEN']}).status==204
      session=role_ctx.request.get(api_path+'/admin/session')
      assert session.status==200 and session.json()['role']=='support'
     else:assert role_ctx.request.get(api_path+'/admin/session').status==401
     secured_page=role_ctx.new_page();secured_page.set_default_timeout(12000)
     seen_errors,seen_writes,seen_media=observe_preview(secured_page)
     visit_preview(secured_page,lambda:secured_page.goto(preview_url),status);denied_preview(secured_page)
     assert not seen_media
     deny_direct(role_ctx,status)
     public_original(secured_page)
     assert not seen_errors and not seen_writes and not seen_media,(role,width)
     reconcile()
    finally:role_ctx.close()
   # A real authorized session, then an explicit API logout on this same
   # browser context, revisited preview denial, and fresh sign-in recovery.
   role_ctx=b.new_context(viewport={'width':width,'height':900},device_scale_factor=1)
   try:
    assert role_ctx.request.post(api_path+'/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status==204
    session=role_ctx.request.get(api_path+'/admin/session')
    assert session.status==200 and session.json()['role']=='admin'
    secured_page=role_ctx.new_page();secured_page.set_default_timeout(12000)
    seen_errors,seen_writes,seen_media=observe_preview(secured_page)
    visit_preview(secured_page,lambda:secured_page.goto(preview_url),200);allowed_preview(secured_page)
    assert seen_media and set(seen_media)=={'GET'}
    assert not seen_errors and not seen_writes
    reconcile()
    assert role_ctx.request.delete(api_path+'/admin/session').status==204
    assert role_ctx.request.get(api_path+'/admin/session').status==401
    seen_media.clear()
    visit_preview(secured_page,secured_page.reload,401);denied_preview(secured_page)
    assert not seen_media
    deny_direct(role_ctx,401,attempt_mutation=False)
    reconcile()
    assert role_ctx.request.post(api_path+'/admin/session',data={'token':os.environ['ADMIN_TOKEN']}).status==204
    restored=role_ctx.request.get(api_path+'/admin/session')
    assert restored.status==200 and restored.json()['role']=='admin'
    visit_preview(secured_page,secured_page.reload,200);allowed_preview(secured_page)
    assert seen_media and set(seen_media)=={'GET'}
    assert not seen_errors and not seen_writes
    reconcile()
   finally:role_ctx.close()
  print('PASS CNT-ADM-PRV-002/CNT-SEC-003','390/1440 actual known private preview and media guest401/support403, denied valid save and publish, old public snapshot unchanged, real logout revisit401 and authorized re-login recovery; read-only browser',flush=True)
  assert not errors,errors;b.close()
 print('PASS: live Svelte + Rust + PG + Redis; guest denied staff, private draft and uploaded media, publish and archive from browser, separate anonymous mobile visitor sees only live content')
finally:
 if server:server.terminate();server.wait(timeout=12)
