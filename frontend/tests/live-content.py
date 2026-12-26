"""Run inside a fresh local DB/Redis/API acceptance harness. Starts Vite in live mode, tests against the real Rust API."""
import os,socket,subprocess,time,uuid,urllib.parse,urllib.request
from playwright.sync_api import sync_playwright,expect
api=os.environ['GRIP_TEST_API']; u=urllib.parse.urlparse(api)
assert u.hostname in ('127.0.0.1','localhost'); slug='live-cms-'+uuid.uuid4().hex[:9]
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
  page.get_by_role('link',name='Tạo nội dung').click()
  page.get_by_label('Tiêu đề',exact=True).fill('Bài viết thử thực tế');page.get_by_label('Slug (đường dẫn công khai)').fill(slug)
  page.get_by_label('Giới thiệu',exact=True).fill('Mẫu kiểm thử tích hợp cục bộ.');page.locator('.block textarea').fill('Bản ghi kiểm thử tổng hợp.')
  page.get_by_role('button',name='Lưu bản nháp',exact=True).click()
  expect(page.get_by_role('status').filter(has_text='Đã lưu bản nháp')).to_be_visible()
  other.goto(base+'/#/content/'+slug);expect(other.get_by_role('heading',name='Nội dung không khả dụng')).to_be_visible()
  page.get_by_role('button',name='Xuất bản ngay').click();page.get_by_role('button',name='Xác nhận',exact=True).click()
  expect(page.get_by_role('status').filter(has_text='Đã cập nhật trạng thái')).to_be_visible()
  other.reload();expect(other.get_by_role('heading',name='Bài viết thử thực tế',exact=True)).to_be_visible()
  page.get_by_role('button',name='Lưu trữ nội dung').click();page.get_by_role('button',name='Xác nhận',exact=True).click()
  expect(page.get_by_role('status').filter(has_text='Đã cập nhật trạng thái')).to_be_visible()
  other.reload();expect(other.get_by_role('heading',name='Nội dung không khả dụng')).to_be_visible()
  assert not errors,errors;b.close()
 print('PASS: live Svelte + Rust + PG + Redis; guest denied staff, private draft, publish and archive from browser, separate anonymous mobile visitor sees only live content')
finally:
 server.terminate();server.wait(timeout=12)
